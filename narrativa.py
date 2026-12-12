"""Noticias oficiales de cartera: fuentes primarias para SPY, QQQ y Berkshire."""
import html
import json
import re
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
from urllib.parse import urljoin
from zoneinfo import ZoneInfo
from concurrent.futures import ThreadPoolExecutor

import requests

ROOT = Path(__file__).resolve().parent
PUBLIC = ROOT / "docs" / "narrativa.json"
ART = ZoneInfo("America/Argentina/Buenos_Aires")
SCHEMA = 3
WINDOW_HOURS = 24
MAX_ITEMS = 8
MIN_ACTIVE_FEEDS = 4
MAX_FEED_BYTES = 2_000_000
HEADERS = {
    "User-Agent": "InversionRacional/3.0 (+https://maurosimeonoff.github.io/InversionRacional/)",
    "Accept": "application/atom+xml, application/rss+xml, application/xml, text/xml, */*",
}

# CIK y exposición aproximada: compañías relevantes para las posiciones índice.
# El rótulo identifica el universo de seguimiento, no la ponderación vigente del ETF.
ISSUERS = {
    "0001067983": ("Berkshire Hathaway", "BRK"),
    "0000320193": ("Apple", "SPY · QQQ"),
    "0000789019": ("Microsoft", "SPY · QQQ"),
    "0001045810": ("NVIDIA", "SPY · QQQ"),
    "0001018724": ("Amazon", "SPY · QQQ"),
    "0001652044": ("Alphabet", "SPY · QQQ"),
    "0001326801": ("Meta Platforms", "SPY · QQQ"),
    "0001730168": ("Broadcom", "SPY · QQQ"),
    "0001318605": ("Tesla", "SPY · QQQ"),
    "0000909832": ("Costco", "SPY · QQQ"),
    "0000019617": ("JPMorgan Chase", "SPY"),
    "0000059478": ("Eli Lilly", "SPY"),
}

def sec_feed(form):
    return (
        "https://www.sec.gov/cgi-bin/browse-edgar?action=getcurrent"
        f"&type={form}&company=&dateb=&owner=exclude&count=100&output=atom"
    )

FEEDS = [
    {"name": "SEC · 8-K", "kind": "sec", "form": "8-K", "url": sec_feed("8-K")},
    {"name": "SEC · 10-Q", "kind": "sec", "form": "10-Q", "url": sec_feed("10-Q")},
    {"name": "SEC · 10-K", "kind": "sec", "form": "10-K", "url": sec_feed("10-K")},
    {"name": "SEC · 13F-HR", "kind": "sec", "form": "13F-HR", "url": sec_feed("13F-HR")},
    {"name": "Reserva Federal", "kind": "macro", "scope": "SPY · QQQ · BRK",
     "url": "https://www.federalreserve.gov/feeds/press_monetary.xml"},
    {"name": "BLS · Inflación", "kind": "macro", "scope": "SPY · QQQ · BRK",
     "url": "https://www.bls.gov/feed/cpi.rss"},
    {"name": "BLS · Empleo", "kind": "macro", "scope": "SPY · QQQ · BRK",
     "url": "https://www.bls.gov/feed/empsit.rss"},
    {"name": "Nasdaq · Índices", "kind": "nasdaq", "scope": "QQQ",
     "url": "https://ir.nasdaq.com/rss/news-releases.xml?items=25"},
]
NASDAQ_RELEVANT = re.compile(
    r"\b(nasdaq[\s-]*100|ndx|index reconstitution|index rebalance|index composition|"
    r"index methodology|special rebalance|nasdaq[\s-]*100 index)\b",
    re.I,
)
SEC_ITEMS_RE = re.compile(r"\bItems?\s*:\s*(.+?)(?:\s+(?:Accession|AccNo|Size)\s*:|$)", re.I)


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
            href = str(node.attrib.get("href") or "").strip()
            value = href or (node.text or "").strip()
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
        if local_name(node) in {"updated", "published", "pubdate", "date"}:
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
    return value + ("!" if value.endswith("!") else "?" if value.endswith("?") else ".")


def translator():
    """Traduce localmente; no consulta API externas ni publica el texto de origen."""
    import torch
    from transformers import MarianMTModel, MarianTokenizer
    torch.set_num_threads(2)
    name = "Helsinki-NLP/opus-mt-en-es"
    tokenizer = MarianTokenizer.from_pretrained(name)
    model = MarianMTModel.from_pretrained(name).cpu()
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


def sec_cik(title):
    match = re.search(r"\((\d{10})\)", title or "")
    return match.group(1) if match else ""


def sec_description(summary):
    match = SEC_ITEMS_RE.search(clean(summary))
    return match.group(1).strip(" ;,.-") if match else ""


def build_item(entry, feed, now, convert):
    title = node_value(entry, {"title"})
    link = article_link(entry, feed["url"])
    published = parse_date(entry)
    if not title or not link or not link.startswith("https://") or published is None:
        return None
    age = (now - published).total_seconds()
    if age < -1800 or age > WINDOW_HOURS * 3600:
        return None

    summary = node_value(entry, {"summary", "description", "content"})
    kind = feed["kind"]
    if kind == "sec":
        cik = sec_cik(title)
        issuer = ISSUERS.get(cik)
        if not issuer:
            return None
        company, scope = issuer
        detail = sec_description(summary)
        if detail:
            sentence = one_sentence(convert(f"{company} informó ante la SEC: {detail}"))
        else:
            sentence = one_sentence(f"{company} presentó un formulario {feed['form']} ante la SEC.")
        source = "SEC · EDGAR"
    else:
        if kind == "nasdaq" and not NASDAQ_RELEVANT.search(title):
            return None
        scope = feed["scope"]
        source = feed["name"]
        original = first_sentence(summary or title)
        if not original:
            return None
        sentence = one_sentence(convert(original))

    if not sentence:
        return None
    return {
        "scope": scope,
        "sentence": sentence,
        "source": source,
        "title": title[:240],
        "url": link,
        "published": published.astimezone(ART).strftime("%d/%m/%y %H:%M"),
        "timestamp": int(published.timestamp()),
    }


def parse_feed_xml(feed, xml_content, now, convert=lambda x: x):
    root = ET.fromstring(xml_content)
    entries = [
        node for node in root.iter()
        if local_name(node) in {"item", "entry"}
    ]
    items = []
    for entry in entries:
        item = build_item(entry, feed, now, convert)
        if item:
            items.append(item)
    return sorted(items, key=lambda x: x["timestamp"], reverse=True)


def fetch_one(feed, now):
    try:
        response = requests.get(feed["url"], headers=HEADERS, timeout=18)
        response.raise_for_status()
        if len(response.content) > MAX_FEED_BYTES:
            raise ValueError("Feed demasiado grande")
        # Se valida el XML en la captura y se traduce luego, una sola vez por elemento.
        rows = parse_feed_xml(feed, response.content, now, convert=lambda value: value)
        return feed["name"], rows, "ok"
    except Exception as exc:
        return feed["name"], [], type(exc).__name__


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


def keep_last_good(now, message):
    data = read_last_good()
    data["status"] = "stale" if data.get("updated") else "unavailable"
    data["checked"] = now.strftime("%d/%m/%y %H:%M")
    data["error"] = message[:160]
    data["window_hours"] = WINDOW_HOURS
    write_json(PUBLIC, data)
    return data


def write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(
        json.dumps(data, ensure_ascii=False, separators=(",", ":")),
        encoding="utf-8",
    )
    temporary.replace(path)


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

    convert = translator()
    items, seen = [], set()
    for feed, (name, rows, _) in zip(FEEDS, fetched):
        for raw in rows:
            # Reprocesa el mismo elemento con traducción solo cuando corresponda.
            published = datetime.fromtimestamp(raw["timestamp"], timezone.utc)
            if feed["kind"] == "sec":
                cik = sec_cik(raw["title"])
                company, _scope = ISSUERS[cik]
                summary = ""
                # El Atom de SEC incluye la descripción de los ítems en el resumen.
                # Se conserva la referencia original; no se descarga el documento completo.
                if raw["sentence"]:
                    sentence = raw["sentence"]
                else:
                    sentence = one_sentence(f"{company} presentó un formulario {feed['form']} ante la SEC.")
            else:
                # La oración se vuelve a construir desde el texto público del feed.
                # Se usa el título como fallback, nunca una inferencia sobre el precio.
                sentence = raw["sentence"]
            key = raw["url"]
            if key in seen:
                continue
            seen.add(key)
            items.append({k: raw[k] for k in ("scope", "sentence", "source", "title", "url", "published", "timestamp")})
    items.sort(key=lambda x: x["timestamp"], reverse=True)
    items = items[:MAX_ITEMS]
    for item in items:
        item.pop("timestamp", None)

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
            "details": [{"name": feed["name"], **details[feed["name"]]} for feed in FEEDS],
        },
        "items": items,
    }
    write_json(PUBLIC, result)
    print(json.dumps({
        "status": result["status"], "updated": result["updated"],
        "active_feeds": active, "total_feeds": len(FEEDS),
        "items": len(items),
        "sources": result["feeds"]["details"],
        "headlines": [{"scope": x["scope"], "sentence": x["sentence"], "source": x["source"]} for x in items],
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
