"""Noticias oficiales y acotadas a las exposiciones de la cartera IR."""
import html
import json
import re
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin
from zoneinfo import ZoneInfo

import requests

ROOT = Path(__file__).resolve().parent
PUBLIC = ROOT / "docs" / "narrativa.json"
ART = ZoneInfo("America/Argentina/Buenos_Aires")
SCHEMA = 3
WINDOW_HOURS = 24
MAX_ITEMS = 8
MIN_ACTIVE_FEEDS = 4
MAX_FEED_BYTES = 1_500_000

HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; InversionRacional/3.0; +https://maurosimeonoff.github.io/InversionRacional/)",
    "Accept": "application/rss+xml, application/atom+xml, application/xml, text/xml, text/html;q=0.9, */*;q=0.8",
}

FEEDS = [
    {"name": "Berkshire Hathaway", "kind": "berkshire", "scope": "BRK",
     "url": f"https://www.berkshirehathaway.com/news/{datetime.now(ART).year}news.html"},
    {"name": "S&P Global · Relaciones con inversores", "kind": "rss_company", "scope": "SPY",
     "url": "https://investor.spglobal.com/rss/pressrelease.aspx"},
    {"name": "Reserva Federal", "kind": "rss", "scope": "SPY · QQQ · BRK",
     "url": "https://www.federalreserve.gov/feeds/press_monetary.xml"},
    {"name": "BLS · Indicadores", "kind": "rss", "scope": "SPY · QQQ · BRK",
     "url": "https://blsmon1.bls.gov/feed/bls_latest.rss"},
    {"name": "Nasdaq · Relaciones con inversores", "kind": "nasdaq_html", "scope": "QQQ",
     "url": "https://nasdaqinc.gcs-web.com/news-and-events/press-releases"},
    {"name": "NVIDIA · Relaciones con inversores", "kind": "rss_company", "scope": "SPY · QQQ",
     "url": "https://nvidianews.nvidia.com/cats/press_release.xml"},
    {"name": "Meta · Relaciones con inversores", "kind": "rss_company", "scope": "SPY · QQQ",
     "url": "https://investor.atmeta.com/rss/pressrelease.aspx"},
    {"name": "Apple · Newsroom", "kind": "rss_company", "scope": "SPY · QQQ",
     "url": "https://www.apple.com/newsroom/rss-feed.rss"},
    {"name": "Microsoft · News", "kind": "rss_company", "scope": "SPY · QQQ",
     "url": "https://news.microsoft.com/feed/"},
]

NASDAQ_INDEX_RE = re.compile(
    r"\b(nasdaq[\s-]*100|ndx|index reconstitution|index rebalance|"
    r"index composition|index methodology|special rebalance)\b", re.I
)
SP500_RE = re.compile(
    r"\b(s\s*&\s*p\s*500|s&p500|s&p 500|sp500|spx)\b", re.I
)
COMPANY_EVENT_RE = re.compile(
    r"\b(quarterly|annual|financial results|earnings|revenue|guidance|outlook|"
    r"acquisition|acquire|merger|dividend|repurchase|buyback|capital return|"
    r"share repurchase|shareholder|board of directors|chief executive|chief financial|"
    r"\bceo\b|\bcfo\b|restructur|layoff|settlement|antitrust|regulatory|"
    r"investor day|material agreement|strategic review)\b", re.I
)
COMPANY_NOISE_RE = re.compile(
    r"\b(product launch|new product|launches|unveils|introduces|showcase|"
    r"developer conference|keynote|gaming|geforce|consumer|software update|"
    r"new platform|new feature|artificial intelligence model|open source model)\b", re.I
)
DATE_BERKSHIRE_RE = re.compile(r"^(January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{1,2},\s+\d{4}$", re.I)
DATE_SPDJ_RE = re.compile(r"Date:\s*([A-Za-z]{3}\s+\d{1,2},\s+\d{4})", re.I)
DATE_STANDALONE_RE = re.compile(r"^([A-Za-z]{3}\s+\d{1,2},\s+\d{4})$")



def clean(value):
    value = html.unescape(value or "")
    value = re.sub(r"(?is)<(script|style).*?>.*?</\1>", " ", value)
    value = re.sub(r"(?s)<[^>]+>", " ", value)
    return re.sub(r"\s+", " ", value).strip()


def local_name(node):
    return node.tag.rsplit("}", 1)[-1].lower()


def node_value(entry, names):
    for node in entry.iter():
        if local_name(node) in names:
            value = " ".join(node.itertext()).strip()
            if not value:
                value = str(node.attrib.get("href") or "").strip()
            if value:
                return clean(value)
    return ""


def article_link(entry, base_url):
    for node in entry.iter():
        if local_name(node) == "link":
            value = str(node.attrib.get("href") or "").strip() or (node.text or "").strip()
            if value.startswith(("https://", "http://")):
                return urljoin(base_url, value)
    for node in entry.iter():
        if local_name(node) == "guid":
            value = (node.text or "").strip()
            if value.startswith(("https://", "http://")):
                return value
    return ""


def parse_date(entry):
    for node in entry.iter():
        if local_name(node) in {"updated", "published", "pubdate", "date", "dc:date"}:
            raw = (node.text or "").strip()
            if not raw:
                continue
            try:
                dt = parsedate_to_datetime(raw)
            except Exception:
                try:
                    dt = datetime.fromisoformat(raw.replace("Z", "+00:00"))
                except Exception:
                    continue
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
            return dt.astimezone(timezone.utc)
    return None


def first_sentence(value):
    value = clean(value)
    if not value:
        return ""
    value = re.sub(r"\bU\.S\.", "US", value)
    value = re.sub(r"\bU\.K\.", "Reino Unido", value)
    parts = re.split(r"(?<=[.!?])\s+(?=[A-ZÁÉÍÓÚÜ0-9¿¡])", value)
    return parts[0].strip()


def one_sentence(value, max_chars=360):
    value = first_sentence(value)
    if not value:
        return ""
    if len(value) > max_chars:
        clipped = value[:max_chars - 1].rsplit(" ", 1)[0].rstrip(" ,;:-")
        value = (clipped or value[:max_chars - 1]) + "…"
    value = value.rstrip(" .;:")
    if value.endswith(("!", "?")):
        return value
    return value + "."


def translator():
    """Traduce localmente, sin API externas ni claves de servicios de terceros."""
    import torch
    from transformers import MarianMTModel, MarianTokenizer
    torch.set_num_threads(2)
    model_name = "Helsinki-NLP/opus-mt-en-es"
    tokenizer = MarianTokenizer.from_pretrained(model_name)
    model = MarianMTModel.from_pretrained(model_name).cpu()
    model.eval()

    def convert(value):
        value = clean(value)
        if not value:
            return ""
        batch = tokenizer([value[:1200]], return_tensors="pt", truncation=True, max_length=256)
        with torch.inference_mode():
            generated = model.generate(**batch, num_beams=3, max_new_tokens=128)
        return clean(tokenizer.batch_decode(generated, skip_special_tokens=True)[0])

    return convert


def within_24h(published, now):
    age = (now - published).total_seconds()
    return -1800 <= age <= WINDOW_HOURS * 3600


def make_rss_item(entry, feed, now):
    title = node_value(entry, {"title"})
    link = article_link(entry, feed["url"])
    published = parse_date(entry)
    if not title or not link or not link.startswith("https://") or published is None:
        return None
    if not within_24h(published, now):
        return None

    if feed["scope"] == "QQQ" and not NASDAQ_INDEX_RE.search(title):
        return None
    if feed["kind"] == "rss_company":
        if not COMPANY_EVENT_RE.search(title) or COMPANY_NOISE_RE.search(title):
            return None

    summary = node_value(entry, {"summary", "description", "content", "encoded"})
    source_text = first_sentence(summary or title)
    if not source_text:
        return None
    return {
        "scope": feed["scope"],
        "source_text": source_text,
        "source": feed["name"],
        "title": title[:240],
        "url": link,
        "published": published.astimezone(ART).strftime("%d/%m/%y %H:%M"),
        "timestamp": int(published.timestamp()),
    }


class OfficialListingParser(HTMLParser):
    """Extrae listados de comunicados oficiales con fecha y enlace explícitos."""
    def __init__(self, kind, now, base_url=""):
        super().__init__(convert_charrefs=True)
        self.kind = kind
        self.now = now
        self.base_url = base_url
        self.in_anchor = False
        self.anchor_href = ""
        self.anchor_text = []
        self.pending_date = None
        self.pending_href = ""
        self.pending_spdj_label = False
        self.items = []

    def handle_starttag(self, tag, attrs):
        if tag.lower() == "a":
            self.in_anchor = True
            self.anchor_href = dict(attrs).get("href", "")
            self.anchor_text = []

    def handle_data(self, data):
        value = clean(data)
        if not value:
            return
        if self.in_anchor:
            self.anchor_text.append(value)
            return

        if self.kind == "berkshire" and self.pending_date:
            self._append(value, self.pending_date, self.pending_href, "BRK", "Berkshire Hathaway")
            self.pending_date = None
            self.pending_href = ""
            return

        if self.kind in {"spdj", "nasdaq_html"}:
            if self.pending_spdj_label:
                self.pending_spdj_label = False
                try:
                    self.pending_date = datetime.strptime(value, "%b %d, %Y").date()
                    return
                except ValueError:
                    self.pending_date = None
            match = DATE_SPDJ_RE.search(value) if self.kind == "spdj" else None
            if match:
                try:
                    self.pending_date = datetime.strptime(match.group(1), "%b %d, %Y").date()
                    return
                except ValueError:
                    self.pending_date = None
            if value.strip() == "Date:":
                self.pending_spdj_label = True
                return
            standalone = DATE_STANDALONE_RE.match(value.strip())
            if standalone:
                try:
                    self.pending_date = datetime.strptime(standalone.group(1), "%b %d, %Y").date()
                    self.pending_title = ""
                    return
                except ValueError:
                    self.pending_date = None
            if self.kind == "nasdaq_html" and self.pending_date and not self.in_anchor:
                self.pending_title = (getattr(self, "pending_title", "") + " " + value).strip()

    def handle_endtag(self, tag):
        if tag.lower() != "a" or not self.in_anchor:
            return
        self.in_anchor = False
        text = clean(" ".join(self.anchor_text))
        href = self.anchor_href
        if self.kind == "berkshire":
            if DATE_BERKSHIRE_RE.match(text):
                try:
                    self.pending_date = datetime.strptime(text, "%B %d, %Y").date()
                    self.pending_href = urljoin("https://www.berkshirehathaway.com/news/", href)
                except ValueError:
                    self.pending_date = None
        elif self.kind == "spdj" and self.pending_date and text:
            self._append(text, self.pending_date, urljoin("https://www.spglobal.com", href), "SPY", "S&P Dow Jones Indices")
            self.pending_date = None
        elif self.kind == "nasdaq_html" and self.pending_date and href:
            title = clean(getattr(self, "pending_title", ""))
            if title:
                self._append(title, self.pending_date, urljoin(self.base_url or "https://nasdaqinc.gcs-web.com/", href), "QQQ", "Nasdaq · Relaciones con inversores")
            self.pending_date = None
            self.pending_title = ""
        self.anchor_href = ""
        self.anchor_text = []

    def _append(self, title, published_date, url, scope, source):
        # Al no existir hora de publicación, solo se acepta el día actual y se muestra sin hora.
        if published_date != self.now.astimezone(ART).date() or not url.startswith("https://"):
            return
        if scope == "SPY" and not SP500_RE.search(title):
            return
        if scope == "QQQ" and not NASDAQ_INDEX_RE.search(title):
            return
        local_midnight = datetime.combine(published_date, datetime.min.time(), ART)
        self.items.append({
            "scope": scope,
            "source_text": first_sentence(title),
            "source": source,
            "title": title[:240],
            "url": url,
            "published": published_date.strftime("%d/%m/%y"),
            "timestamp": int(local_midnight.timestamp()),
        })


def parse_official_html(feed, content, now):
    parser = OfficialListingParser(feed["kind"], now, feed["url"])
    parser.feed(content.decode("utf-8", errors="replace") if isinstance(content, bytes) else content)
    return parser.items


def fetch_one(feed, now):
    try:
        response = requests.get(feed["url"], headers=HEADERS, timeout=20)
        response.raise_for_status()
        if len(response.content) > MAX_FEED_BYTES:
            raise ValueError("Fuente demasiado grande")
        if feed["kind"] in {"berkshire", "spdj", "nasdaq_html"}:
            rows = parse_official_html(feed, response.content, now)
        else:
            root = ET.fromstring(response.content)
            rows = []
            for entry in root.iter():
                if local_name(entry) in {"item", "entry"}:
                    item = make_rss_item(entry, feed, now)
                    if item:
                        rows.append(item)
        rows.sort(key=lambda item: item["timestamp"], reverse=True)
        return feed["name"], rows, "ok"
    except Exception as exc:
        status = f"HTTP {exc.response.status_code}" if isinstance(exc, requests.HTTPError) and exc.response is not None else type(exc).__name__
        return feed["name"], [], status


def read_last_good():
    try:
        data = json.loads(PUBLIC.read_text(encoding="utf-8"))
        if data.get("schema") == SCHEMA and isinstance(data.get("items"), list):
            return data
    except Exception:
        pass
    return {
        "schema": SCHEMA, "status": "unavailable", "updated": None,
        "window_hours": WINDOW_HOURS, "items": [],
        "feeds": {"active": 0, "total": len(FEEDS), "details": []},
    }


def write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(
        json.dumps(data, ensure_ascii=False, separators=(",", ":")),
        encoding="utf-8",
    )
    temporary.replace(path)


def keep_last_good(now, message):
    data = read_last_good()
    data["status"] = "stale" if data.get("updated") else "unavailable"
    data["checked"] = now.strftime("%d/%m/%y %H:%M")
    data["error"] = message[:160]
    data["window_hours"] = WINDOW_HOURS
    write_json(PUBLIC, data)
    return data


def actualizar_noticias():
    now = datetime.now(timezone.utc)
    with ThreadPoolExecutor(max_workers=len(FEEDS)) as pool:
        fetched = list(pool.map(lambda feed: fetch_one(feed, now), FEEDS))
    details = {
        name: {"status": status, "items": len(rows)}
        for name, rows, status in fetched
    }
    active = sum(detail["status"] == "ok" for detail in details.values())
    if active < MIN_ACTIVE_FEEDS:
        return keep_last_good(
            now.astimezone(ART),
            f"Solo respondieron {active} de {len(FEEDS)} fuentes oficiales.",
        )

    candidates, seen = [], set()
    for _, rows, _ in fetched:
        for item in rows:
            if item["url"] not in seen:
                seen.add(item["url"])
                candidates.append(item)
    candidates.sort(key=lambda item: item["timestamp"], reverse=True)
    candidates = candidates[:MAX_ITEMS]

    if candidates:
        try:
            convert = translator()
            for item in candidates:
                translated = one_sentence(convert(item.pop("source_text")))
                if not translated:
                    raise ValueError("La traducción produjo una oración vacía.")
                item["sentence"] = translated
        except Exception as exc:
            return keep_last_good(
                now.astimezone(ART),
                f"La traducción local no está disponible: {type(exc).__name__}.",
            )

    public_items = []
    for item in candidates:
        public_items.append({
            key: item[key]
            for key in ("scope", "sentence", "source", "title", "url", "published")
        })

    local_now = now.astimezone(ART)
    result = {
        "schema": SCHEMA,
        "status": "ok" if active == len(FEEDS) else "degraded",
        "updated": local_now.strftime("%d/%m/%y %H:%M"),
        "timezone": "America/Argentina/Buenos_Aires",
        "window_hours": WINDOW_HOURS,
        "feeds": {
            "active": active,
            "total": len(FEEDS),
            "details": [
                {"name": feed["name"], **details[feed["name"]]}
                for feed in FEEDS
            ],
        },
        "items": public_items,
    }
    write_json(PUBLIC, result)
    print(json.dumps({
        "status": result["status"],
        "updated": result["updated"],
        "active_feeds": active,
        "total_feeds": len(FEEDS),
        "items": len(public_items),
        "sources": result["feeds"]["details"],
        "preview": [
            {"scope": item["scope"], "sentence": item["sentence"], "source": item["source"]}
            for item in public_items
        ],
    }, ensure_ascii=False))
    return result


if __name__ == "__main__":
    data = actualizar_noticias()
    print(json.dumps({
        "status": data.get("status"),
        "updated": data.get("updated") or data.get("checked"),
        "active_feeds": data.get("feeds", {}).get("active", 0),
        "total_feeds": data.get("feeds", {}).get("total", len(FEEDS)),
        "items": len(data.get("items", [])),
        "error": data.get("error"),
    }, ensure_ascii=False, indent=2))
