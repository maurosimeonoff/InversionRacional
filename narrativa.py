"""Narrativa de mercados: captura, lectura abierta, agrupación y ranking editorial."""
import hashlib
import html
import json
import math
import os
import re
import xml.etree.ElementTree as ET
from collections import Counter
from datetime import datetime, timedelta, timezone
from difflib import SequenceMatcher
from email.utils import parsedate_to_datetime
from pathlib import Path
from zoneinfo import ZoneInfo
from concurrent.futures import ThreadPoolExecutor

import requests

ROOT = Path(__file__).resolve().parent
HISTORY = Path(os.environ.get("NARRATIVA_HISTORY_PATH", str(ROOT / "data" / "narrativa_historico.json")))
PUBLIC = ROOT / "docs" / "narrativa.json"
ART = ZoneInfo("America/Argentina/Buenos_Aires")
SCHEMA = 2
WINDOW_DAYS = 30
MAX_DAILY = 8
MAX_ARTICLES = 80
MAX_BODY_ARTICLES = 60
MAX_BODY_CHARS = 1500
MAX_OBSERVATIONS = 300
MAX_BYTES = 180_000
MAX_AGE_HOURS = 24
MIN_ACTIVE = 10

# WSJ y MarketWatch integran Dow Jones: dos marcas, una sola voz editorial.
SOURCES = {
    "Reuters": ("Reuters", "https://news.google.com/rss/search?q=when%3A1d%20site%3Areuters.com%20(markets%20OR%20business%20OR%20economy)&hl=en-US&gl=US&ceid=US:en", "reuters.com"),
    "AP": ("Associated Press", "https://news.google.com/rss/search?q=when%3A1d%20site%3Aapnews.com%20(business%20OR%20markets%20OR%20economy)&hl=en-US&gl=US&ceid=US:en", "apnews.com"),
    "Bloomberg": ("Bloomberg", "https://www.bloomberg.com/feeds/markets/news.rss", None),
    "WSJ": ("Dow Jones", "https://feeds.content.dowjones.io/public/rss/RSSMarketsMain", None),
    "MarketWatch": ("Dow Jones", "https://feeds.content.dowjones.io/public/rss/mw_bulletins", None),
    "Financial Times": ("Financial Times", "https://www.ft.com/markets?format=rss", None),
    "Nasdaq": ("Nasdaq", "https://www.nasdaq.com/feed/rssoutbound?category=Markets", None),
    "CNBC": ("CNBC", "https://www.cnbc.com/id/100003114/device/rss/rss.html", None),
    "BBC": ("BBC", "https://feeds.bbci.co.uk/news/business/rss.xml", None),
    "Investing.com": ("Investing.com", "https://www.investing.com/rss/news_25.rss", None),
    "New York Times": ("New York Times", "https://rss.nytimes.com/services/xml/rss/nyt/Business.xml", None),
    "Federal Reserve": ("Federal Reserve", "https://www.federalreserve.gov/feeds/press_all.xml", None),
}
HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; InversionRacional/2.0; +https://maurosimeonoff.github.io/InversionRacional/)",
    "Accept": "application/rss+xml, application/atom+xml, application/xml, text/xml, text/html;q=0.9, */*;q=0.8",
}
STOP = set("""a an the and or but of for to in on at by with from as after before amid over under into across against its their his her they them it this that these those is are was were be been being have has had will would could should can may might says said say according new latest today live update updates more less than about between while during ahead back down up higher lower market markets stock stocks investor investors wall street global daily week year years what how why""".split())
NOISE = re.compile(
    r"\b(personal finance|financial advisor|financial adviser|financial planning|retirement|retire|401k|ira|tax.?loss harvesting|mutual funds|"
    r"my financial adviser|my financial advisor|my portfolio|how should i|should i sell|"
    r"wedding|divorce|lifestyle|cord.?cutting|tv viewers|sports|celebrity|horoscope|giveaway|"
    r"sponsored|stock picks|stocks to buy|stocks to watch|analyst ratings|price target|"
    r"upgraded to|downgraded to|opinion|editorial|columnist|letter to|how to|podcast|videos?|"
    r"watch live|watch now|market talk|economic calendar|chart of the week|stock.?market winners|"
    r"where to look|stocks? that were up at least|shareholders? vote|celebrity|horoscope|hemp|cannabis|thc|cyber monday|black friday|extended sale|investingpro|discount|coupon|special offer|promotional content)\b",
    re.I,
)
MARKET_TITLE = re.compile(
    r"\b(markets?|stock market|stocks?|shares?|equities|equity|bonds?|treasur(?:y|ies)|"
    r"yields?|indices|indexes|index|futures?|options|forex|currenc(?:y|ies)|oil|crude|brent|wti|"
    r"gold|silver|copper|commodit(?:y|ies)|bitcoin|crypto|etf|federal reserve|the fed|fed|"
    r"interest rates?|rate cuts?|rate hikes?|inflation|cpi|ppi|gdp|employment|payrolls?|"
    r"unemployment|wages?|wall street|s\s*&\s*p 500|nasdaq|dow jones|russell 2000|earnings|"
    r"revenue|profits?|dividends?|valuation|valuations|sell.?off|rally|credit spreads?|"
    r"market cap|initial public offering|ipo|buybacks?|tariffs?|trade deficit|trade war|"
    r"central bank|monetary policy|fiscal policy|economic growth|recession|manufacturing|"
    r"pmi|business activity|economic|mining|miners?|bank(?:s|ing)?|merger|acquisition|semiconductor|chipmaker|"
    r"technology stocks?|ai stocks?|private credit|debt|bond auction|treasury auction|"
    r"currency|dollar|euro|yen|sterling|oil prices?|natural gas|copper prices?)\b",
    re.I,
)
LEVEL_RANK = {"T": 0, "B": 1, "C": 2}


def clean(value):
    value = html.unescape(value or "")
    value = re.sub(r"(?is)<(script|style).*?>.*?</\1>", " ", value)
    value = re.sub(r"(?s)<[^>]+>", " ", value)
    return re.sub(r"\s+", " ", value).strip()


def node_value(entry, names):
    for node in entry.iter():
        if node.tag.rsplit("}", 1)[-1].lower() in names:
            value = (node.text or node.attrib.get("href") or "").strip()
            if value:
                return value
    return ""


def parse_date(entry):
    for node in entry.iter():
        if node.tag.rsplit("}", 1)[-1].lower() in {"pubdate", "published", "updated", "date"}:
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
            return dt.timestamp()
    return None


def publisher_url(entry):
    for node in entry.iter():
        if node.tag.rsplit("}", 1)[-1].lower() == "source":
            value = str(node.attrib.get("url") or "").strip()
            if value.startswith("http"):
                return value
    return ""


def article_link(entry):
    for node in entry:
        if node.tag.rsplit("}", 1)[-1].lower() == "link":
            value = (node.text or node.attrib.get("href") or "").strip()
            if value.startswith("http"):
                return value
    for node in entry.iter():
        if node.tag.rsplit("}", 1)[-1].lower() == "guid" and (node.text or "").startswith("http"):
            return node.text.strip()
    return ""


def publisher_matches(url, expected_domain):
    if not expected_domain:
        return True
    from urllib.parse import urlparse
    host = (urlparse(str(url or "")).hostname or "").lower().removeprefix("www.")
    return host == expected_domain or host.endswith("." + expected_domain)


def tokens(text):
    return [w for w in re.findall(r"[a-z][a-z0-9]{2,}", (text or "").lower()) if w not in STOP]


def relevant(source, title, summary="", link=""):
    headline = clean(title)
    if not headline or NOISE.search(headline):
        return False
    if re.search(r"/(?:video|videos)/|\.(?:mp4|m3u8)(?:\?|$)", str(link), re.I):
        return False
    return bool(MARKET_TITLE.search(headline))


def fetch_one(item, now):
    name, (group, url, expected_domain) = item
    try:
        response = requests.get(url, headers=HEADERS, timeout=20)
        response.raise_for_status()
        root = ET.fromstring(response.content)
        entries = [e for e in root.iter() if e.tag.rsplit("}", 1)[-1].lower() in {"item", "entry"}]
        out = []
        for entry in entries[:60]:
            title = clean(node_value(entry, {"title"}))
            link = article_link(entry)
            publisher = publisher_url(entry)
            # Google News lleva el link de lectura y el dominio del medio en <source url>.
            if expected_domain and not publisher_matches(publisher, expected_domain):
                continue
            ts = parse_date(entry)
            if not title or not link or ts is None:
                continue
            age = now - ts
            if age < -1800 or age > MAX_AGE_HOURS * 3600:
                continue
            summary = clean(node_value(entry, {"description", "summary", "content"}))[:900]
            if not relevant(name, title, summary, link):
                continue
            out.append({
                "source": name, "group": group, "ts": int(ts), "link": link,
                "publisher_url": publisher, "title": title, "summary": summary,
                "text": summary or title, "level": "B" if summary else "T",
                "tokens": tokens(title + " " + summary),
            })
        return name, out[:MAX_ARTICLES], "ok"
    except Exception as exc:
        return name, [], type(exc).__name__


def read_body(article):
    """Lee solo el contenido que el editor deja accesible; jamás sortea paywalls."""
    try:
        response = requests.get(article["link"], headers=HEADERS, timeout=8, allow_redirects=True)
        if response.status_code >= 400:
            return article
        content_type = response.headers.get("content-type", "").lower()
        if content_type and "html" not in content_type and "xml" not in content_type:
            return article
        import trafilatura
        body = trafilatura.extract(
            response.text,
            include_comments=False,
            include_tables=False,
            favor_precision=True,
        )
        body = clean(body)[:MAX_BODY_CHARS] if body else ""
        if body and len(body) >= 180:
            article["text"] = body
            article["level"] = "C"
    except Exception:
        pass
    return article


def read_bodies(articles):
    ordered = sorted(articles, key=lambda x: (x["ts"], LEVEL_RANK.get(x["level"], 0)), reverse=True)
    selected_ids = {id(x) for x in ordered[:MAX_BODY_ARTICLES]}
    selected = [x for x in articles if id(x) in selected_ids]
    with ThreadPoolExecutor(max_workers=12) as pool:
        list(pool.map(read_body, selected))
    for article in articles:
        if article.get("level") == "C":
            article["tokens"] = tokens(article["title"] + " " + article.get("text", "")[:500])
        else:
            article["tokens"] = tokens(article["title"] + " " + article.get("summary", "")[:500])
    return articles


def similarity(a, b):
    if not a or not b:
        return 0.0
    ca, cb = Counter(a), Counter(b)
    shared = set(ca) & set(cb)
    if not shared:
        return 0.0
    dot = sum(ca[x] * cb[x] for x in shared)
    na = math.sqrt(sum(v * v for v in ca.values()))
    nb = math.sqrt(sum(v * v for v in cb.values()))
    cosine = dot / (na * nb) if na and nb else 0.0
    overlap = len(shared) / min(len(set(a)), len(set(b)))
    return max(cosine, overlap * 0.78)


def headline_key(value):
    return " ".join(tokens(re.sub(r"[^a-z0-9 ]", " ", (value or "").casefold())))


def deduplicate_articles(articles):
    """Colapsa titulares casi idénticos para que una republicación no sume otra voz."""
    unique = []
    for article in sorted(articles, key=lambda x: (LEVEL_RANK.get(x.get("level"), 0), x["ts"]), reverse=True):
        key = headline_key(article["title"])
        duplicate = next((x for x in unique if key and SequenceMatcher(None, key, headline_key(x["title"])).ratio() >= 0.92), None)
        if duplicate is None:
            item = dict(article)
            item["reprints"] = []
            unique.append(item)
        elif article["source"] != duplicate["source"]:
            duplicate["reprints"].append({
                "source": article["source"], "group": article["group"],
                "title": article["title"], "link": article["link"],
                "ts": article["ts"], "level": article["level"],
            })
    return unique


def cluster(articles, embeddings=None):
    notes = deduplicate_articles(articles)
    if not notes:
        return []
    if embeddings is None:
        from sentence_transformers import SentenceTransformer
        texts = [f'{x["title"]}. {x.get("text", x.get("summary", ""))[:500]}' for x in notes]
        model = SentenceTransformer(
            "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2",
            device="cpu",
        )
        embeddings = model.encode(texts, normalize_embeddings=True, show_progress_bar=False, batch_size=32)

    import numpy as np
    vectors = np.asarray(embeddings, dtype=float)
    if vectors.shape[0] != len(notes):
        raise ValueError("La matriz semántica no coincide con la cantidad de titulares.")
    if not np.all(np.isfinite(vectors)):
        raise ValueError("La matriz semántica contiene valores no finitos.")
    norms = np.linalg.norm(vectors, axis=1, keepdims=True)
    vectors = vectors / np.maximum(norms, 1e-12)
    similarities = np.clip(vectors @ vectors.T, -1.0, 1.0)
    clusters = [[i] for i in range(len(notes))]
    while len(clusters) > 1:
        best_distance, best_pair = float("inf"), None
        for i in range(len(clusters) - 1):
            for j in range(i + 1, len(clusters)):
                mean_similarity = float(similarities[np.ix_(clusters[i], clusters[j])].mean())
                distance = 1.0 - mean_similarity
                if distance < best_distance:
                    best_distance, best_pair = distance, (i, j)
        # Umbral conservador para no fusionar temas distintos por compartir palabras macro.
        if best_pair is None or best_distance > 0.46:
            break
        i, j = best_pair
        clusters[i] = sorted(clusters[i] + clusters[j])
        del clusters[j]

    themes = []
    for members_idx in clusters:
        members = [notes[i] for i in members_idx]
        center = vectors[members_idx].mean(axis=0)
        representative = max(members_idx, key=lambda i: float(vectors[i] @ center))
        primary = notes[representative]
        primary_articles = sorted(members, key=lambda x: (LEVEL_RANK.get(x["level"], 0), x["ts"]), reverse=True)
        all_sources = sorted({a["source"] for a in members} | {r["source"] for a in members for r in a.get("reprints", [])})
        vote_groups = {a["group"] for a in members}
        tokens_union = sorted({w for a in members for w in a["tokens"]})
        themes.append({
            "rep": primary,
            "articles": primary_articles,
            "sources": all_sources,
            "votes": len(vote_groups),
            "count": len(members),
            "tokens": tokens_union[:24],
            "last_ts": max(a["ts"] for a in members),
        })
    themes.sort(key=lambda x: (x["votes"], x["last_ts"], x["count"]), reverse=True)
    return themes


def translator():
    """Traducción local, sin API externa, claves ni servicios pagos."""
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
        batch = tokenizer([value[:900]], return_tensors="pt", truncation=True, max_length=192)
        with torch.inference_mode():
            generated = model.generate(**batch, num_beams=3, max_new_tokens=96)
        translated = tokenizer.batch_decode(generated, skip_special_tokens=True)[0]
        translated = clean(translated).replace(" & ", " y ")
        translated = re.sub(r"\s+([,.;:!?])", r"\1", translated)
        return translated[:240].strip()

    return convert


def first_sentences(text, limit=2):
    value = clean(text)
    if not value:
        return ""
    parts = re.split(r"(?<=[.!?])\s+(?=[A-ZÁÉÍÓÚ0-9])", value)
    chosen = [p.strip() for p in parts if len(p.strip()) >= 35][:limit]
    return " ".join(chosen) if chosen else value[:320]


def label_theme(theme):
    text = " ".join(a["title"] for a in theme["articles"]).lower()
    patterns = [
        (r"\b(federal reserve|the fed|fed|interest rate|rate cut|rate hike|central bank)\b", "Fed y tasas"),
        (r"\b(inflation|cpi|ppi|consumer prices|producer prices)\b", "Inflación"),
        (r"\b(treasury|bond|yield|debt auction|credit spread)\b", "Bonos y crédito"),
        (r"\b(oil|crude|brent|wti|natural gas|opec)\b", "Petróleo y energía"),
        (r"\b(gold|silver|copper|metals?)\b", "Metales"),
        (r"\b(mining|miners?|mine|lithium|uranium)\b", "Minería y commodities"),
        (r"\b(nvidia|semiconductor|chip|artificial intelligence| ai )\b", "Tecnología y chips"),
        (r"\b(earnings|revenue|profit|quarterly results|guidance)\b", "Resultados"),
        (r"\b(bank|banks|banking|private credit)\b", "Bancos y crédito"),
        (r"\b(tariff|trade war|trade deficit|trade policy)\b", "Comercio global"),
        (r"\b(dollar|euro|yen|sterling|forex|currency)\b", "Divisas"),
        (r"\b(bitcoin|crypto|cryptocurrency)\b", "Criptoactivos"),
        (r"\b(merger|acquisition|takeover|buyout)\b", "Fusiones y compras"),
        (r"\b(gdp|employment|payroll|recession|economic growth|pmi)\b", "Economía global"),
        (r"\b(sp 500|s&p 500|nasdaq|dow jones|equities|stock market)\b", "Acciones globales"),
    ]
    return next((name for pattern, name in patterns if re.search(pattern, text, re.I)), "Mercados globales")


def read_history():
    try:
        obj = json.loads(HISTORY.read_text(encoding="utf-8"))
        if obj.get("schema") == SCHEMA and isinstance(obj.get("snapshots"), list):
            return obj
    except Exception:
        pass
    return {"schema": SCHEMA, "snapshots": []}


def trim_history(history, day):
    cutoff = (datetime.strptime(day, "%Y-%m-%d").date() - timedelta(days=WINDOW_DAYS - 1)).isoformat()
    snapshots = [
        {"date": x["date"], "active_groups": max(1, int(x.get("active_groups", 1))),
         "topics": x.get("topics", [])[:MAX_DAILY]}
        for x in history.get("snapshots", [])
        if cutoff <= str(x.get("date", "")) <= day
    ]
    snapshots.sort(key=lambda x: x["date"])
    while sum(len(x["topics"]) for x in snapshots) > MAX_OBSERVATIONS:
        snapshots.pop(0)
    result = {"schema": SCHEMA, "window_days": WINDOW_DAYS, "snapshots": snapshots}
    while len(json.dumps(result, ensure_ascii=False, separators=(",", ":")).encode("utf-8")) > MAX_BYTES and len(snapshots) > 1:
        snapshots.pop(0)
    result["snapshots"] = snapshots
    return result


def identify(themes, snapshots, day):
    prior = [t for s in snapshots for t in s.get("topics", [])]
    used, result = set(), []
    for theme in themes:
        best_id, best_score = None, 0.0
        for old in prior:
            old_id = str(old.get("id", ""))
            if old_id and old_id not in used:
                score = similarity(theme["tokens"], old.get("tokens", []))
                if score > best_score:
                    best_id, best_score = old_id, score
        if best_id and best_score >= 0.34:
            topic_id = best_id
        else:
            seed = day + "|" + "|".join(theme["tokens"][:8]) + "|" + theme["rep"]["title"]
            topic_id = hashlib.sha1(seed.encode("utf-8")).hexdigest()[:12]
        used.add(topic_id)
        result.append({**theme, "id": topic_id, "is_new": not bool(best_id and best_score >= 0.34)})
    return result


def score_themes(themes, snapshots, day, now):
    day_dt = datetime.strptime(day, "%Y-%m-%d").date()
    oldest = datetime.strptime(snapshots[0]["date"], "%Y-%m-%d").date() if snapshots else day_dt
    available_days = max(1, min(7, (day_dt - oldest).days + 1))
    recent_days = [(day_dt - timedelta(days=offset)).isoformat() for offset in reversed(range(available_days))]
    previous = {}
    for snap in snapshots:
        for topic in snap.get("topics", []):
            previous[topic.get("id")] = topic
    result = []
    for theme in themes:
        age_hours = max(0.0, (now.timestamp() - int(theme["last_ts"])) / 3600)
        present_dates = {s["date"] for s in snapshots if s["date"] in recent_days and any(t.get("id") == theme["id"] for t in s.get("topics", []))}
        present_dates.add(day)
        persistence = len(present_dates) / available_days
        score = (
            45 * min(int(theme["votes"]) / 5, 1.0)
            + 30 * persistence
            + 25 * (0.5 ** (age_hours / 18))
        )
        old = previous.get(theme["id"])
        delta = round(score - float(old.get("score", score)), 1) if old else None
        history_bars = []
        for history_day in recent_days:
            if history_day == day:
                history_bars.append(int(theme["votes"]))
                continue
            old_topic = next((t for s in snapshots if s["date"] == history_day for t in s.get("topics", []) if t.get("id") == theme["id"]), None)
            history_bars.append(int(old_topic.get("votes", 0)) if old_topic else 0)
        result.append({
            **theme, "score": round(score, 1), "delta": delta,
            "days_present": len(present_dates), "history": history_bars,
            "last_hours": round(age_hours, 1),
        })
    result.sort(key=lambda x: (x["score"], x["votes"], x["last_ts"]), reverse=True)
    return result

def make_conclusion(theme, convert):
    # Prioriza cuerpo abierto; después, bajada RSS y finalmente título.
    best = max(theme["articles"], key=lambda a: (LEVEL_RANK.get(a.get("level"), 0), a["ts"]))
    source_text = best.get("text") or best.get("summary") or best["title"]
    summary = first_sentences(source_text, 2)
    translated = convert(summary) if convert else summary
    translated = clean(translated)
    if len(translated) > 140:
        clipped = translated[:137].rsplit(" ", 1)[0].rstrip(" ,;:-")
        translated = (clipped or translated[:137]) + "…"
    return translated, best.get("level", "T")


def serialize_articles(theme):
    articles = []
    for article in theme["articles"]:
        articles.append({
            "source": article["source"], "title": article["title"][:180],
            "url": article["link"], "date": datetime.fromtimestamp(article["ts"], ART).strftime("%d/%m %H:%M"),
            "level": article.get("level", "T"),
        })
        for reprint in article.get("reprints", []):
            articles.append({
                "source": reprint["source"], "title": reprint["title"][:180],
                "url": reprint["link"], "date": datetime.fromtimestamp(reprint["ts"], ART).strftime("%d/%m %H:%M"),
                "level": reprint.get("level", "T"),
            })
    # Hasta ocho referencias por tema; el contenido de los artículos nunca se publica.
    return articles[:8]


def write_json(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(obj, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    tmp.replace(path)


def keep_last_good(message, now):
    history = trim_history(read_history(), now.date().isoformat())
    write_json(HISTORY, history)
    try:
        obj = json.loads(PUBLIC.read_text(encoding="utf-8"))
        if obj.get("schema") != SCHEMA:
            raise ValueError("schema anterior")
    except Exception:
        obj = {
            "schema": SCHEMA, "updated": None, "themes": [],
            "feeds": {"active": 0, "total": len(SOURCES), "editorial_groups": len({x[0] for x in SOURCES.values()}), "details": []},
        }
    obj["status"] = "stale" if obj.get("updated") else "unavailable"
    obj["checked"] = now.strftime("%d/%m/%y %H:%M")
    obj["error"] = message[:180]
    obj["window_hours"] = MAX_AGE_HOURS
    obj["history"] = {
        "window_days": WINDOW_DAYS, "snapshots": len(history["snapshots"]),
        "observations": sum(len(x["topics"]) for x in history["snapshots"]),
    }
    write_json(PUBLIC, obj)
    return obj


def actualizar_narrativa():
    now = datetime.now(ART)
    day = now.date().isoformat()
    with ThreadPoolExecutor(max_workers=len(SOURCES)) as pool:
        fetched = list(pool.map(lambda item: fetch_one(item, now.timestamp()), SOURCES.items()))
    feed_details = {name: {"status": status, "articles": len(rows)} for name, rows, status in fetched}
    articles = [article for _, rows, _ in fetched for article in rows]
    active = sum(info["status"] == "ok" for info in feed_details.values())
    if active < MIN_ACTIVE:
        return keep_last_good(f"Solo respondieron {active} de {len(SOURCES)} fuentes.", now)

    try:
        read_bodies(articles)
        capture = {
            "notes_total": len(articles),
            "body_attempted": min(MAX_BODY_ARTICLES, len(articles)),
            "feeds_with_notes": sum(info["articles"] > 0 for info in feed_details.values()),
            "levels": dict(Counter(article.get("level", "T") for article in articles)),
        }
        themes = cluster(articles)
        history = trim_history(read_history(), day)
        prior_snapshots = [x for x in history["snapshots"] if x["date"] != day]
        assigned = identify(themes, prior_snapshots, day)
        ranked = score_themes(assigned, prior_snapshots, day, now)[:MAX_DAILY]

        try:
            convert = translator()
        except Exception as exc:
            print("Traducción local no disponible; se preserva el idioma de origen:", type(exc).__name__)
            convert = lambda value: value

        public_themes, daily_topics = [], []
        for theme in ranked:
            conclusion, level = make_conclusion(theme, convert)
            sources = theme["sources"]
            groups = {a["group"] for a in theme["articles"]}
            public_themes.append({
                "id": theme["id"], "label": label_theme(theme),
                "conclusion": conclusion, "level": level,
                "score": theme["score"], "delta": theme["delta"],
                "is_new": theme["is_new"], "source_count": len(groups),
                "sources": sources, "history": theme["history"],
                "days_present": theme["days_present"],
                "last_hours": theme["last_hours"],
                "articles": serialize_articles(theme),
            })
            daily_topics.append({
                "id": theme["id"], "title": theme["rep"]["title"][:180],
                "tokens": theme["tokens"][:18], "votes": theme["votes"],
                "sources": sources[:10], "score": theme["score"],
                "last_ts": int(theme["last_ts"]),
            })

        snapshots = [x for x in prior_snapshots if x["date"] != day]
        snapshots.append({
            "date": day,
            "active_groups": len({SOURCES[name][0] for name, info in feed_details.items() if info["status"] == "ok"}),
            "topics": daily_topics,
        })
        history = trim_history({"schema": SCHEMA, "snapshots": snapshots}, day)
        status = "ok" if active >= 10 else "degraded"
        result = {
            "schema": SCHEMA, "status": status,
            "updated": now.strftime("%d/%m/%y %H:%M"),
            "timezone": "America/Argentina/Buenos_Aires",
            "window_hours": MAX_AGE_HOURS,
            "feeds": {
                "active": active, "total": len(SOURCES),
                "editorial_groups": len({x[0] for x in SOURCES.values()}),
                "details": [{"name": name, **feed_details[name]} for name in SOURCES],
            },
            "themes": public_themes,
            "capture": capture,
            "history": {
                "window_days": WINDOW_DAYS, "snapshots": len(history["snapshots"]),
                "observations": sum(len(x["topics"]) for x in history["snapshots"]),
            },
        }
        write_json(HISTORY, history)
        write_json(PUBLIC, result)
        print(json.dumps({
            "feeds": feed_details,
            "active": active,
            "themes": [{"label": x["label"], "conclusion": x["conclusion"], "score": x["score"], "sources": x["sources"]} for x in public_themes],
            "capture": capture,
        }, ensure_ascii=False))
        return result
    except Exception as exc:
        return keep_last_good(f"Captura o procesamiento no disponible: {type(exc).__name__}.", now)


if __name__ == "__main__":
    data = actualizar_narrativa()
    print(json.dumps({
        "status": data.get("status"), "updated": data.get("updated"),
        "feeds": data.get("feeds", {}).get("active"), "total": data.get("feeds", {}).get("total"),
        "themes": len(data.get("themes", [])), "history": data.get("history", {}),
        "error": data.get("error"),
    }, ensure_ascii=False, indent=2))
