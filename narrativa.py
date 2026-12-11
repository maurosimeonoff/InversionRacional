"""Narrativa: recopilación de titulares de mercados y persistencia acotada."""
import hashlib
import html
import json
import math
import os
import re
import xml.etree.ElementTree as ET
from collections import Counter
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
from zoneinfo import ZoneInfo
from concurrent.futures import ThreadPoolExecutor

import requests

ROOT = Path(__file__).resolve().parent
HISTORY = Path(os.environ.get("NARRATIVA_HISTORY_PATH", str(ROOT / "data" / "narrativa_historico.json")))
PUBLIC = ROOT / "docs" / "narrativa.json"
ART = ZoneInfo("America/Argentina/Buenos_Aires")
SCHEMA = 1
WINDOW_DAYS = 30
MAX_DAILY = 10
MAX_OBSERVATIONS = 300
MAX_BYTES = 180_000
MAX_AGE_HOURS = 72
MIN_ACTIVE = 4
SOURCES = {
    "Bloomberg": ("Bloomberg", "https://www.bloomberg.com/feeds/markets/news.rss"),
    "Reuters": ("Reuters", "https://news.google.com/rss/search?q=when:7d+site:reuters.com/markets+-site:reuters.com/markets/companies+-site:reuters.com/markets/quote&ceid=US:en&hl=en-US&gl=US"),
    "WSJ": ("Dow Jones", "https://feeds.content.dowjones.io/public/rss/RSSMarketsMain"),
    "MarketWatch": ("Dow Jones", "https://feeds.marketwatch.com/marketwatch/topstories"),
    "Financial Times": ("Financial Times", "https://www.ft.com/markets?format=rss"),
    "CNBC": ("CNBC", "https://search.cnbc.com/rs/search/combinedcms/view.xml?partnerId=wrss01&id=20409666"),
    "Nasdaq": ("Nasdaq", "https://www.nasdaq.com/feed/rssoutbound?category=Markets"),
}
HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; InversionRacional/1.0; +https://maurosimeonoff.github.io/InversionRacional/)"}
STOP = set("""a an the and or but of for to in on at by with from as after before amid over under into across against its their his her they them it this that these those is are was were be been being have has had will would could should can may might says said say according new latest today live update updates more less than about between while during ahead back down up higher lower market markets stock stocks investor investors wall street global daily week year years""".split())
MARKET = set("""share shares stock stocks equity equities bond bonds treasury treasuries yield yields index indices futures options trading exchange sp500 nasdaq dow russell ftse dax nikkei currency currencies forex dollar euro yen pound commodities commodity oil crude brent wti gold silver copper naturalgas bitcoin etf fund funds rate rates fed federalreserve ecb bank banks inflation earnings profit profits revenue dividends ipo acquisition merger buyback valuation chip chips nvidia apple microsoft amazon company companies corporate deal deals ceo semiconductor listing takeover technology""".split())
NOISE = re.compile(r"\b(personal finance|retirement|wedding|divorce|lifestyle|cord.?cutting|tv viewers|sports|celebrity|horoscope|giveaway|sponsored|stock picks|stocks to buy|stocks to watch|analyst ratings|price target|upgraded to|downgraded to|opinion|editorial|columnist|letter to|how to|podcast|video:|watch:)\b", re.I)


def clean(value):
    value = html.unescape(value or "")
    value = re.sub(r"(?is)<(script|style).*?>.*?</\1>", " ", value)
    value = re.sub(r"(?s)<[^>]+>", " ", value)
    return re.sub(r"\s+", " ", value).strip()


def parse_date(entry):
    for node in entry.iter():
        if node.tag.rsplit("}", 1)[-1] in {"pubDate", "published", "updated"} and (node.text or "").strip():
            raw = node.text.strip()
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


def parse_link(entry):
    for node in entry:
        if node.tag.rsplit("}", 1)[-1] == "link":
            value = (node.text or node.attrib.get("href") or "").strip()
            if value.startswith("http"):
                return value
    return ""


def tokens(text):
    return [w for w in re.findall(r"[a-z][a-z0-9]{2,}", (text or "").lower()) if w not in STOP]


def relevant(source, title, summary):
    text = f"{title} {summary}".lower()
    if not title or NOISE.search(text):
        return False
    words = set(re.findall(r"[a-z][a-z0-9]{1,}", text))
    return bool(words & MARKET)


def fetch_one(item, now):
    name, (group, url) = item
    try:
        response = requests.get(url, headers=HEADERS, timeout=(7, 18))
        response.raise_for_status()
        root = ET.fromstring(response.content)
        entries = [e for e in root.iter() if e.tag.rsplit("}", 1)[-1] in {"item", "entry"}]
        out = []
        for entry in entries[:24]:
            title_node = next((n for n in entry if n.tag.rsplit("}", 1)[-1] == "title"), None)
            title = clean(title_node.text if title_node is not None else "")
            link = parse_link(entry)
            ts = parse_date(entry)
            if not title or not link or ts is None or now - ts < -1800 or now - ts > MAX_AGE_HOURS * 3600:
                continue
            summary_node = next((n for n in entry if n.tag.rsplit("}", 1)[-1] in {"description", "summary", "content"}), None)
            summary = clean("".join(summary_node.itertext()) if summary_node is not None else "")[:220]
            if relevant(name, title, summary):
                out.append({"source": name, "group": group, "ts": int(ts), "link": link, "title": title, "tokens": tokens(title)})
        return name, out, "ok"
    except Exception as exc:
        return name, [], type(exc).__name__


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


def cluster(articles):
    unique = {}
    for article in sorted(articles, key=lambda x: x["ts"], reverse=True):
        key = (article["link"], re.sub(r"\W+", "", article["title"].casefold()))
        unique.setdefault(key, article)
    groups = []
    for article in unique.values():
        best, score = None, 0.0
        for candidate in groups:
            value = max(similarity(article["tokens"], x["tokens"]) for x in candidate[:5])
            if value > score:
                best, score = candidate, value
        if best is not None and score >= 0.40:
            best.append(article)
        else:
            groups.append([article])
    themes = []
    for members in groups:
        sources = sorted({x["source"] for x in members})
        editorial = sorted({x["group"] for x in members})
        def rep_score(candidate):
            centrality = sum(similarity(candidate["tokens"], x["tokens"]) for x in members) / len(members)
            penalty = 0.18 if re.search(r"\b(opinion|column|commentary|analyst|price target)\b", candidate["title"], re.I) else 0
            return centrality - penalty, len(candidate["title"]), candidate["ts"]
        rep = max(members, key=rep_score)
        themes.append({"rep": rep, "sources": sources, "votes": len(editorial),
                       "count": len(members), "tokens": sorted({w for x in members for w in x["tokens"]})[:16]})
    themes.sort(key=lambda x: (x["votes"], x["count"], x["rep"]["ts"]), reverse=True)
    return themes[:MAX_DAILY]


def translator():
    try:
        import argostranslate.package as package
        import argostranslate.translate as translate
    except ImportError as exc:
        raise RuntimeError("No está instalada la traducción local Argos.") from exc
    def get():
        installed = translate.get_installed_languages()
        en = next((x for x in installed if x.code == "en"), None)
        es = next((x for x in installed if x.code == "es"), None)
        return en.get_translation(es) if en and es else None
    engine = get()
    if engine is None:
        package.update_package_index()
        model = next((x for x in package.get_available_packages() if x.from_code == "en" and x.to_code == "es"), None)
        if model is None:
            raise RuntimeError("No se encontró el modelo local inglés-español.")
        package.install_from_path(model.download())
        engine = get()
    if engine is None:
        raise RuntimeError("No se pudo activar el modelo local inglés-español.")
    glossary = [
        (r"\bFederal Reserve\b", "Reserva Federal"), (r"\bthe Fed\b|\bFed\b", "la Reserva Federal"),
        (r"\bTreasuries\b", "bonos del Tesoro"), (r"\bselloff\b", "ventas generalizadas"),
        (r"\brally\b", "repunte"), (r"\bshares\b|\bstocks\b|\bequities\b", "acciones"),
        (r"\bbonds\b", "bonos"), (r"\byields\b", "rendimientos"), (r"\bfutures\b", "futuros"),
        (r"\brate cuts\b", "recortes de tasas"), (r"\brate hikes\b", "subas de tasas"),
        (r"\bearnings\b", "ganancias"), (r"\bprice target\b", "precio objetivo"),
    ]
    def convert(text):
        value = clean(engine.translate(text))
        for pattern, replacement in glossary:
            value = re.sub(pattern, replacement, value, flags=re.I)
        value = value.strip(" \t\r\n\"'“”‘’.-;:")
        if value:
            value = value[0].upper() + value[1:]
            if value[-1] not in ".!?":
                value += "."
        return value
    return convert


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
    snapshots = [x for x in history.get("snapshots", []) if cutoff <= str(x.get("date", "")) <= day]
    snapshots.sort(key=lambda x: x["date"])
    snapshots = [{"date": x["date"], "active_groups": max(1, int(x.get("active_groups", 1))),
                  "topics": x.get("topics", [])[:MAX_DAILY]} for x in snapshots]
    while sum(len(x["topics"]) for x in snapshots) > MAX_OBSERVATIONS:
        snapshots.pop(0)
    result = {"schema": SCHEMA, "window_days": WINDOW_DAYS, "snapshots": snapshots}
    while len(json.dumps(result, ensure_ascii=False, separators=(",", ":")).encode("utf-8")) > MAX_BYTES and len(snapshots) > 1:
        snapshots.pop(0)
    result["snapshots"] = snapshots
    return result


def identify(themes, snapshots, day):
    prior = [t for s in snapshots for t in s.get("topics", [])]
    used, out = set(), []
    for theme in themes:
        best_id, best_score = None, 0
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
        out.append({**theme, "id": topic_id})
    return out


def thermometer(history, convert):
    snapshots = history.get("snapshots", [])
    if not snapshots:
        return []
    topics = {}
    for snap in snapshots:
        for topic in snap.get("topics", []):
            topics.setdefault(topic["id"], []).append((snap, topic))
    latest = datetime.strptime(snapshots[-1]["date"], "%Y-%m-%d").date()
    rows = []
    for topic_id, observations in topics.items():
        observations.sort(key=lambda x: x[0]["date"])
        last_snapshot, last_topic = observations[-1]
        age = (latest - datetime.strptime(last_snapshot["date"], "%Y-%m-%d").date()).days
        if age > 7 and len(observations) < 2:
            continue
        present = {s["date"] for s, _ in observations}
        streak = 0
        fecha_esperada = latest
        for snap in reversed(snapshots):
            fecha_snap = datetime.strptime(snap["date"], "%Y-%m-%d").date()
            if fecha_snap != fecha_esperada or snap["date"] not in present:
                break
            streak += 1
            fecha_esperada -= timedelta(days=1)
        coverage = sum(100 * int(t.get("votes", 1)) / max(1, int(s.get("active_groups", 1))) for s, t in observations) / len(observations)
        por_fecha = {s["date"]: t for s, t in observations}
        recientes = snapshots[-3:]
        anteriores = snapshots[-14:-3]
        if len(recientes) < 3 or len(anteriores) < 11:
            trend = "sin base"
        else:
            promedio_reciente = sum(
                int(por_fecha[s["date"]].get("votes", 1)) if s["date"] in por_fecha else 0
                for s in recientes
            ) / 3
            promedio_anterior = sum(
                int(por_fecha[s["date"]].get("votes", 1)) if s["date"] in por_fecha else 0
                for s in anteriores
            ) / 11
            ratio = promedio_reciente / promedio_anterior if promedio_anterior else (2 if promedio_reciente else 1)
            trend = "sube" if ratio > 1.15 else "baja" if ratio < 0.85 else "estable"
        daily = []
        for snap in snapshots[-14:]:
            daily.append(next((int(t.get("votes", 1)) for s, t in observations if s["date"] == snap["date"]), 0))
        rows.append({"id": topic_id, "title": convert(last_topic["title"]),
                     "days_present": len(observations), "streak": streak,
                     "coverage": round(coverage, 1), "trend": trend, "history": daily,
                     "sources": sorted({v for _, t in observations for v in t.get("sources", [])}),
                     "last_seen": last_snapshot["date"]})
    rows.sort(key=lambda x: (x["days_present"], x["coverage"], x["streak"], x["last_seen"]), reverse=True)
    return rows[:8]


def write_json(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(obj, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    tmp.replace(path)


def keep_last_good(message, now):
    # Incluso cuando no haya novedades, elimina del histórico los días que ya vencieron.
    history = trim_history(read_history(), now.date().isoformat())
    write_json(HISTORY, history)
    try:
        obj = json.loads(PUBLIC.read_text(encoding="utf-8"))
    except Exception:
        obj = {"schema": SCHEMA, "updated": None, "cables": [], "thermometer": [],
               "feeds": {"active": 0, "total": len(SOURCES), "details": []}}
    obj["status"] = "stale" if obj.get("updated") else "unavailable"
    obj["checked"] = now.strftime("%d/%m/%y %H:%M")
    obj["error"] = message[:180]
    obj["history"] = {"window_days": WINDOW_DAYS, "snapshots": len(history["snapshots"]),
                      "observations": sum(len(x["topics"]) for x in history["snapshots"]),
                      "max_observations": MAX_OBSERVATIONS}
    write_json(PUBLIC, obj)
    return obj


def actualizar_narrativa():
    now = datetime.now(ART)
    day = now.date().isoformat()
    with ThreadPoolExecutor(max_workers=len(SOURCES)) as pool:
        fetched = list(pool.map(lambda item: fetch_one(item, now.timestamp()), SOURCES.items()))
    feeds = {name: {"status": status, "articles": len(rows)} for name, rows, status in fetched}
    articles = [article for _, rows, _ in fetched for article in rows]
    active = sum(x["status"] == "ok" for x in feeds.values())
    if active < MIN_ACTIVE:
        return keep_last_good(f"Solo respondieron {active} de {len(SOURCES)} fuentes.", now)
    themes = cluster(articles)
    if not themes:
        return keep_last_good("No hubo titulares de mercado válidos en las últimas 72 horas.", now)
    try:
        convert = translator()
        history = trim_history(read_history(), day)
        assigned = identify(themes, history["snapshots"], day)
        cables, daily = [], []
        for theme in assigned[:MAX_DAILY]:
            rep = theme["rep"]
            translated = convert(rep["title"])
            if not translated:
                raise RuntimeError("Un titular quedó sin traducción.")
            cables.append({"date": datetime.fromtimestamp(rep["ts"], ART).strftime("%d/%m/%y %H:%M"),
                           "title": translated, "original": rep["title"], "url": rep["link"],
                           "sources": theme["sources"], "votes": theme["votes"]})
            daily.append({"id": theme["id"], "title": rep["title"][:180],
                          "tokens": theme["tokens"][:16], "votes": theme["votes"],
                          "sources": theme["sources"][:7]})
        snapshots = [x for x in history["snapshots"] if x["date"] != day]
        snapshots.append({"date": day, "active_groups": len({x["group"] for x in articles}), "topics": daily})
        history = trim_history({"schema": SCHEMA, "snapshots": snapshots}, day)
        result = {"schema": SCHEMA, "status": "ok" if active == len(SOURCES) else "degraded",
                  "updated": now.strftime("%d/%m/%y %H:%M"), "timezone": "America/Argentina/Buenos_Aires",
                  "feeds": {"active": active, "total": len(SOURCES),
                            "editorial_groups": len({x[0] for x in SOURCES.values()}),
                            "details": [{"name": name, **feeds[name]} for name in SOURCES]},
                  "cables": cables, "thermometer": thermometer(history, convert),
                  "history": {"window_days": WINDOW_DAYS, "snapshots": len(history["snapshots"]),
                              "observations": sum(len(x["topics"]) for x in history["snapshots"]),
                              "max_observations": MAX_OBSERVATIONS}}
        write_json(HISTORY, history)
        write_json(PUBLIC, result)
        return result
    except Exception as exc:
        return keep_last_good(f"Traducción o histórico no disponible: {type(exc).__name__}.", now)


if __name__ == "__main__":
    data = actualizar_narrativa()
    print(json.dumps({"status": data.get("status"), "updated": data.get("updated"),
                      "feeds": data.get("feeds", {}).get("active"),
                      "cables": len(data.get("cables", [])),
                      "thermometer": len(data.get("thermometer", [])),
                      "history": data.get("history", {}), "error": data.get("error")},
                     ensure_ascii=False, indent=2))
