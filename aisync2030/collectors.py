# -*- coding: utf-8 -*-
"""Realtime collection layer: concurrent multi-source fetch + unified time-window filter.

Four channel types:
  1) Official / mainstream media RSS & Atom (authoritative first-party sources)
  2) Google News RSS multi-query aggregation (long-tail outlets + Chinese media; realtime and corroboration)
  3) Hacker News Algolia API (community heat and early signals)
  4) arXiv Atom API (research frontier)
"""
from __future__ import annotations

import json
import re
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import timedelta

from . import config as C
from .model import Item, clean_text, new_item, parse_date, utcnow

ATOM_NS = "{http://www.w3.org/2005/Atom}"
DC_NS = "{http://purl.org/dc/elements/1.1/}"


def fetch(url: str, timeout: int = C.HTTP_TIMEOUT) -> bytes | None:
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": C.USER_AGENT,
            "Accept": "application/rss+xml, application/atom+xml, application/xml, application/json, text/xml, */*",
            "Accept-Language": "en-US,en;q=0.9,zh-CN;q=0.8",
            "Accept-Encoding": "identity",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = resp.read()
            return data if data else None
    except Exception:
        return None


def _child_text(node, *names: str) -> str:
    for name in names:
        el = node.find(name)
        if el is not None:
            if el.text and el.text.strip():
                return el.text
            # Atom links carry the URL in the href attribute
            if el.get("href"):
                return el.get("href")
        # Fall back to a namespace-qualified match
        el = node.find(ATOM_NS + name) if not name.startswith("{") else None
        if el is not None and el.text:
            return el.text
    return ""


def _parse_feed(data: bytes, source: dict) -> list[dict]:
    try:
        root = ET.fromstring(data)
    except Exception:
        # Some feeds carry a BOM or invalid chars; do one lenient cleanup pass
        try:
            txt = data.decode("utf-8", "ignore")
            txt = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", txt)
            root = ET.fromstring(txt)
        except Exception:
            return []
    out: list[dict] = []
    entries = root.findall(".//item")
    is_atom = False
    if not entries:
        entries = root.findall(".//" + ATOM_NS + "entry")
        is_atom = True
    for e in entries:
        if is_atom:
            title = clean_text(_child_text(e, ATOM_NS + "title"), 400)
            link = ""
            for lk in e.findall(ATOM_NS + "link"):
                if lk.get("rel") in (None, "alternate") and lk.get("href"):
                    link = lk.get("href")
                    break
            summary = clean_text(_child_text(e, ATOM_NS + "summary", ATOM_NS + "content"), 1600)
            pub = _child_text(e, ATOM_NS + "published", ATOM_NS + "updated", DC_NS + "date")
        else:
            title = clean_text(_child_text(e, "title"), 400)
            link = clean_text(_child_text(e, "link"), 600)
            if not link:
                for lk in e.findall("link"):
                    if lk.get("href"):
                        link = lk.get("href")
                        break
            summary = clean_text(_child_text(e, "description", "content:encoded", DC_NS + "description"), 1600)
            pub = _child_text(e, "pubDate", DC_NS + "date", "date")
        if not title or not link:
            continue
        publisher = ""
        src = e.find("source")
        if src is not None and src.text:
            publisher = clean_text(src.text, 80)
        out.append({"title": title, "url": link, "summary": summary,
                    "published_raw": pub, "publisher": publisher})
    return out


def _has_cjk(s: str) -> bool:
    return any("\u4e00" <= ch <= "\u9fff" for ch in (s or ""))


def _english_only(s: str) -> str:
    """Strip CJK characters (e.g. a Chinese publisher suffix) so reports stay English."""
    if not s or not _has_cjk(s):
        return s or ""
    s = re.sub(r"[\u4e00-\u9fff]+", "", s)
    s = re.sub(r"\s{2,}", " ", s)
    return re.sub(r"[\s\-–—|,、]+$", "", s).strip()


def _within(raw: str, start) -> tuple[bool, str]:
    dt = parse_date(raw)
    if dt is None:
        return True, ""   # keep undated items; they score lower on unknown freshness
    return dt >= start, dt.isoformat()


def collect_rss(start, log: list[str], enabled_ids: set[str] | None = None) -> list[Item]:
    sources = [s for s in C.RSS_SOURCES if not enabled_ids or s["id"] in enabled_ids]

    def work(s: dict):
        data = fetch(s["url"])
        if not data:
            return s["name"], [], "fetch failed"
        raw = _parse_feed(data, s)
        items: list[Item] = []
        for r in raw[: C.MAX_PER_SOURCE * 3]:
            ok, iso = _within(r["published_raw"], start)
            if not ok:
                continue
            items.append(new_item(
                title=r["title"], url=r["url"], summary=r["summary"],
                source=s["name"], source_id=s["id"], source_type="rss",
                authority=s["authority"], region=s["region"], published=iso,
                sources=[s["name"]], urls=[r["url"]],
            ))
            if len(items) >= C.MAX_PER_SOURCE:
                break
        return s["name"], items, f"{len(items)} items"

    return _parallel(sources, work, "RSS", log)


def collect_google_news(start, log: list[str]) -> list[Item]:
    def work(spec):
        query, region = spec
        q = urllib.parse.quote(query)
        url = (f"https://news.google.com/rss/search?q={q}"
               f"&hl={'zh-CN' if region == 'cn' else 'en-US'}"
               f"&gl={'CN' if region == 'cn' else 'US'}"
               f"&ceid={'CN:zh-Hans' if region == 'cn' else 'US:en'}")
        data = fetch(url)
        if not data:
            return query, [], "fetch failed"
        raw = _parse_feed(data, {"kind": "rss"})
        items: list[Item] = []
        for r in raw:
            ok, iso = _within(r["published_raw"], start)
            if not ok:
                continue
            publisher = r.get("publisher", "")
            if _has_cjk(publisher):
                publisher = "Chinese-language outlet"
            title = re.sub(r"\s+-\s+[^-]{2,40}$", "", r["title"]).strip()
            items.append(new_item(
                title=title, url=r["url"], summary=_english_only(r["summary"]),
                source=publisher or "Google News", source_id="gnews",
                source_type="news", authority=0.62, region=region, published=iso,
                sources=[publisher or "Google News"], urls=[r["url"]],
            ))
        return query, items, f"{len(items)} items"

    return _parallel(C.GOOGLE_NEWS_QUERIES, work, "Google News", log)


def collect_hn(start, log: list[str]) -> list[Item]:
    ts = int(start.timestamp())

    def work(query):
        params = urllib.parse.urlencode({
            "query": query, "tags": "story",
            "numericFilters": f"created_at_i>{ts}",
            "hitsPerPage": 60,
        })
        data = fetch(f"https://hn.algolia.com/api/v1/search_by_date?{params}")
        if not data:
            return query, [], "fetch failed"
        try:
            payload = json.loads(data.decode("utf-8", "ignore"))
        except Exception:
            return query, [], "parse failed"
        items: list[Item] = []
        for h in payload.get("hits", []):
            title = clean_text(h.get("title") or h.get("story_title"), 400)
            if not title:
                continue
            oid = h.get("objectID", "")
            link = h.get("url") or h.get("story_url") or f"https://news.ycombinator.com/item?id={oid}"
            dt = parse_date(h.get("created_at"))
            if dt is None or dt < start:
                continue
            points = int(h.get("points") or 0)
            comments = int(h.get("num_comments") or 0)
            items.append(new_item(
                title=title, url=link, summary="", source="Hacker News",
                source_id="hn", source_type="hn", authority=0.66, region="global",
                published=dt.isoformat(), engagement=points + comments * 2,
                sources=["Hacker News"], urls=[link],
            ))
        return query, items, f"{len(items)} items"

    return _parallel(C.HN_QUERIES, work, "Hacker News", log)


def collect_arxiv(start, log: list[str]) -> list[Item]:
    params = urllib.parse.urlencode({
        "search_query": C.ARXIV_QUERY,
        "sortBy": "submittedDate", "sortOrder": "descending",
        "max_results": 80, "start": 0,
    })
    url = f"https://export.arxiv.org/api/query?{params}"
    data = fetch(url, timeout=30)
    items: list[Item] = []
    if not data:
        log.append("[arXiv] fetch failed (skipped)")
        return items
    try:
        root = ET.fromstring(data)
    except Exception:
        log.append("[arXiv] parse failed (skipped)")
        return items
    for e in root.findall(ATOM_NS + "entry"):
        title = clean_text(_child_text(e, ATOM_NS + "title"), 400)
        link = _child_text(e, ATOM_NS + "id")
        summary = clean_text(_child_text(e, ATOM_NS + "summary"), 1800)
        pub = _child_text(e, ATOM_NS + "published", ATOM_NS + "updated")
        dt = parse_date(pub)
        if dt is None or dt < start:
            continue
        authors = [clean_text(a.findtext(ATOM_NS + "name") or "", 60)
                   for a in e.findall(ATOM_NS + "author")]
        cats = [c.get("term", "") for c in e.findall(ATOM_NS + "category")]
        aid = link.rsplit("/", 1)[-1] if link else ""
        items.append(new_item(
            title=title, url=link,
            summary=(f"[{', '.join(cats[:3])}] " if cats else "") + summary,
            source="arXiv", source_id="arxiv", source_type="arxiv",
            authority=0.88, region="global", published=dt.isoformat(),
            sources=[f"arXiv {aid}"] + [f"Authors: {', '.join(authors[:3])}" if authors else ""],
            urls=[link],
        ))
    log.append(f"[arXiv] {len(items)} items")
    return items


def _parallel(specs, work, label: str, log: list[str]) -> list[Item]:
    collected: list[Item] = []
    ok = 0
    with ThreadPoolExecutor(max_workers=C.MAX_WORKERS) as pool:
        futures = {pool.submit(work, s): s for s in specs}
        for f in as_completed(futures):
            try:
                key, items, msg = f.result()
                if "failed" not in msg.lower():
                    ok += 1
                collected.extend(items)
                label_key = "Chinese-language query" if _has_cjk(str(key)) else str(key)[:52]
                log.append(f"[{label}] {label_key}: {msg}")
            except Exception as exc:
                log.append(f"[{label}] error: {type(exc).__name__}: {exc}")
    log.append(f"[{label}] {ok}/{len(specs)} channels OK, {len(collected)} items total")
    return collected


def collect_all(hours: int = C.DEFAULT_HOURS, log: list[str] | None = None):
    """Return (items, meta). All channels run concurrently; one failure never breaks the run."""
    log = log if log is not None else []
    end = utcnow()
    start = end - timedelta(hours=hours)
    log.append(f"Collection window: {start.isoformat()} -> {end.isoformat()} ({hours}h)")

    buckets = []
    with ThreadPoolExecutor(max_workers=4) as pool:
        futs = {
            "rss": pool.submit(collect_rss, start, log),
            "news": pool.submit(collect_google_news, start, log),
            "hn": pool.submit(collect_hn, start, log),
            "arxiv": pool.submit(collect_arxiv, start, log),
        }
        for key, f in futs.items():
            try:
                buckets.append((key, f.result()))
            except Exception as exc:
                log.append(f"[{key}] channel error: {exc}")

    items: list[Item] = []
    by_channel: dict[str, int] = {}
    for key, bucket in buckets:
        by_channel[key] = len(bucket)
        items.extend(bucket)
    meta = {
        "window_start": start.isoformat(),
        "window_end": end.isoformat(),
        "hours": hours,
        "raw_total": len(items),
        "by_channel": by_channel,
        "log": list(log),
    }
    return items, meta


# ================================================================
# 3D, VFX & TECH STREAM COLLECTORS
# ================================================================
def collect_vfx_rss(start, log: list[str], enabled_ids: set[str] | None = None) -> list[Item]:
    sources = [s for s in C.VFX_RSS_SOURCES if not enabled_ids or s["id"] in enabled_ids]

    def work(s: dict):
        data = fetch(s["url"])
        if not data:
            return s["name"], [], "fetch failed"
        raw = _parse_feed(data, s)
        items: list[Item] = []
        for r in raw[: C.MAX_PER_SOURCE * 3]:
            ok, iso = _within(r["published_raw"], start)
            if not ok:
                continue
            items.append(new_item(
                title=r["title"], url=r["url"], summary=r["summary"],
                source=s["name"], source_id=s["id"], source_type="rss",
                authority=s["authority"], region=s["region"], published=iso,
                sources=[s["name"]], urls=[r["url"]], stream="vfx3d",
            ))
            if len(items) >= C.MAX_PER_SOURCE:
                break
        return s["name"], items, f"{len(items)} items"

    return _parallel(sources, work, "VFX-RSS", log)


def collect_vfx_google_news(start, log: list[str]) -> list[Item]:
    def work(spec):
        query, region = spec
        q = urllib.parse.quote(query)
        url = (f"https://news.google.com/rss/search?q={q}"
               "&hl=en-US&gl=US&ceid=US:en")
        data = fetch(url)
        if not data:
            return query, [], "fetch failed"
        raw = _parse_feed(data, {"kind": "rss"})
        items: list[Item] = []
        for r in raw:
            ok, iso = _within(r["published_raw"], start)
            if not ok:
                continue
            publisher = _english_only(r.get("publisher", "")) or "Google News"
            title = re.sub(r"\s+-\s+[^-]{2,40}$", "", r["title"]).strip()
            items.append(new_item(
                title=title, url=r["url"], summary=_english_only(r["summary"]),
                source=publisher, source_id="vfx_gnews",
                source_type="news", authority=0.64, region=region, published=iso,
                sources=[publisher], urls=[r["url"]], stream="vfx3d",
            ))
        return query, items, f"{len(items)} items"

    return _parallel(C.VFX_GOOGLE_NEWS_QUERIES, work, "VFX-News", log)


def collect_vfx_hn(start, log: list[str]) -> list[Item]:
    ts = int(start.timestamp())

    def work(query):
        params = urllib.parse.urlencode({
            "query": query, "tags": "story",
            "numericFilters": f"created_at_i>{ts}",
            "hitsPerPage": 40,
        })
        data = fetch(f"https://hn.algolia.com/api/v1/search_by_date?{params}")
        if not data:
            return query, [], "fetch failed"
        try:
            payload = json.loads(data.decode("utf-8", "ignore"))
        except Exception:
            return query, [], "parse failed"
        items: list[Item] = []
        for h in payload.get("hits", []):
            title = clean_text(h.get("title") or h.get("story_title"), 400)
            if not title:
                continue
            oid = h.get("objectID", "")
            link = h.get("url") or h.get("story_url") or f"https://news.ycombinator.com/item?id={oid}"
            dt = parse_date(h.get("created_at"))
            if dt is None or dt < start:
                continue
            points = int(h.get("points") or 0)
            comments = int(h.get("num_comments") or 0)
            items.append(new_item(
                title=title, url=link, summary="", source="Hacker News",
                source_id="vfx_hn", source_type="hn", authority=0.66, region="global",
                published=dt.isoformat(), engagement=points + comments * 2,
                sources=["Hacker News"], urls=[link], stream="vfx3d",
            ))
        return query, items, f"{len(items)} items"

    return _parallel(C.VFX_HN_QUERIES, work, "VFX-HN", log)


def collect_vfx_arxiv(start, log: list[str]) -> list[Item]:
    params = urllib.parse.urlencode({
        "search_query": C.VFX_ARXIV_QUERY,
        "sortBy": "submittedDate", "sortOrder": "descending",
        "max_results": 60, "start": 0,
    })
    url = f"https://export.arxiv.org/api/query?{params}"
    data = fetch(url, timeout=30)
    items: list[Item] = []
    if not data:
        log.append("[VFX-arXiv] fetch failed (skipped)")
        return items
    try:
        root = ET.fromstring(data)
    except Exception:
        log.append("[VFX-arXiv] parse failed (skipped)")
        return items
    for e in root.findall(ATOM_NS + "entry"):
        title = clean_text(_child_text(e, ATOM_NS + "title"), 400)
        link = _child_text(e, ATOM_NS + "id")
        summary = clean_text(_child_text(e, ATOM_NS + "summary"), 1800)
        pub = _child_text(e, ATOM_NS + "published", ATOM_NS + "updated")
        dt = parse_date(pub)
        if dt is None or dt < start:
            continue
        authors = [clean_text(a.findtext(ATOM_NS + "name") or "", 60)
                   for a in e.findall(ATOM_NS + "author")]
        cats = [c.get("term", "") for c in e.findall(ATOM_NS + "category")]
        aid = link.rsplit("/", 1)[-1] if link else ""
        cat_tag = f"[{', '.join(cats[:3])}] " if cats else ""
        auth_tag = f"Authors: {', '.join(authors[:3])}. " if authors else ""
        items.append(new_item(
            title=title, url=link,
            summary=f"{cat_tag}{auth_tag}{summary}",
            source="arXiv Graphics/CV", source_id="arxiv_vfx", source_type="arxiv",
            authority=0.90, region="global", published=dt.isoformat(),
            sources=[f"arXiv {aid}"],
            urls=[link], stream="vfx3d",
        ))
    log.append(f"[VFX-arXiv] {len(items)} items")
    return items


def collect_vfx_all(hours: int = C.VFX_DEFAULT_HOURS, log: list[str] | None = None):
    """Collect 3D, VFX, Animation, Generative Media & Compositing intelligence concurrently."""
    log = log if log is not None else []
    end = utcnow()
    start = end - timedelta(hours=hours)
    log.append(f"[VFX] Collection window: {start.isoformat()} -> {end.isoformat()} ({hours}h)")

    buckets = []
    with ThreadPoolExecutor(max_workers=4) as pool:
        futs = {
            "rss": pool.submit(collect_vfx_rss, start, log),
            "news": pool.submit(collect_vfx_google_news, start, log),
            "hn": pool.submit(collect_vfx_hn, start, log),
            "arxiv": pool.submit(collect_vfx_arxiv, start, log),
        }
        for key, f in futs.items():
            try:
                buckets.append((key, f.result()))
            except Exception as exc:
                log.append(f"[VFX-{key}] channel error: {exc}")

    items: list[Item] = []
    by_channel: dict[str, int] = {}
    for key, bucket in buckets:
        by_channel[key] = len(bucket)
        items.extend(bucket)
    meta = {
        "window_start": start.isoformat(),
        "window_end": end.isoformat(),
        "hours": hours,
        "raw_total": len(items),
        "by_channel": by_channel,
        "log": list(log),
    }
    return items, meta

