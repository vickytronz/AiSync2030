# -*- coding: utf-8 -*-
"""Context engine — the core of BOT RADAR.

Not just "fetching news", but building persistent intelligence context:
  1. Normalisation and cross-source dedupe (one event covered by 10 outlets -> 1 event + 10 sources)
  2. Entity recognition (companies / models / institutions / regulators) and multi-label classification
  3. Story clustering (merge multiple angles of the same event into one storyline)
  4. Historical memory (state/history.json): new event vs continuing coverage, linked to prior days
  5. Importance scoring: authority x corroboration x entities x signals x freshness x community x novelty x continuity
  6. Trend signals: rising entities, domain heat, region split, risk density
"""
from __future__ import annotations

import json
import math
import os
import re
from collections import Counter, defaultdict
from dataclasses import replace
from datetime import timedelta

from . import config as C
from .model import Item, clean_text, normalize_title, parse_date, title_tokens, utcnow


# ------------------------------------------------------------ Entities / classification / signals
def _compile_entities():
    table = []
    for canonical, aliases in C.ENTITIES.items():
        for alias in aliases:
            pattern = r"(?<![a-z0-9])" + re.escape(alias.lower()) + r"(?![a-z0-9])"
            table.append((canonical, re.compile(pattern, re.I)))
    return table


_ENTITY_RES = _compile_entities()


def extract_entities(text: str) -> list[str]:
    if not text:
        return []
    found = set()
    for canonical, rx in _ENTITY_RES:
        if rx.search(text):
            found.add(canonical)
    return sorted(found)


def detect_signals(text: str) -> tuple[list[str], int]:
    low = (text or "").lower()
    hits = [kw for kw in C.SIGNAL_KEYWORDS if kw in low]
    return hits, sum(C.SIGNAL_KEYWORDS[k] for k in hits)


def classify(text: str) -> tuple[str, list[str]]:
    low = (text or "").lower()
    scores = []
    for cat in C.CATEGORIES:
        s = sum(1 for kw in cat["kw"] if kw in low)
        # Longer keyword matches carry more weight
        s += sum(1 for kw in cat["kw"] if len(kw) > 9 and kw in low)
        scores.append((s, cat["id"]))
    scores.sort(reverse=True)
    primary = scores[0][1] if scores[0][0] > 0 else C.DEFAULT_CATEGORY
    secondary = [cid for s, cid in scores[1:3] if s > 0]
    return primary, [primary] + secondary


def has_any(text: str, keywords: list[str]) -> bool:
    low = (text or "").lower()
    return any(k in low for k in keywords)


# ------------------------------------------------------------ Relevance gate
def _build_core_matchers():
    latin = []
    cjk = []
    for term in C.CORE_STRONG:
        if re.search(r"[\u4e00-\u9fff]", term):
            cjk.append(term)
        else:
            latin.append(re.escape(term))
    for term in C.CORE_WEAK:
        if re.search(r"[\u4e00-\u9fff]", term):
            cjk.append("W:" + term)   # Track weak terms separately from strong ones
        else:
            latin.append("W:" + re.escape(term))
    strong_lat = [x for x in latin if not x.startswith("W:")]
    weak_lat = [x[2:] for x in latin if x.startswith("W:")]
    rx_strong = re.compile(r"(?<![a-z0-9])(?:" + "|".join(sorted(strong_lat, key=len, reverse=True)) + r")(?![a-z0-9])", re.I)
    rx_weak = re.compile(r"(?<![a-z0-9])(?:" + "|".join(sorted(weak_lat, key=len, reverse=True)) + r")(?![a-z0-9])", re.I)
    strong_cjk = [x for x in cjk if not x.startswith("W:")]
    weak_cjk = [x[2:] for x in cjk if x.startswith("W:")]
    return rx_strong, rx_weak, strong_cjk, weak_cjk


_RX_STRONG, _RX_WEAK, _CJK_STRONG, _CJK_WEAK = _build_core_matchers()
_RX_CJK = re.compile(r"[\u4e00-\u9fff]")


def is_relevant(it: Item) -> bool:
    """The news (Google News) channel must pass a title-level AI/tech relevance test."""
    if it.source_type != "news":
        return True
    title = it.title or ""
    text = title.lower()
    # Retail stock-tip listicles are not AI/tech reporting, even when they name
    # a chipmaker — drop them before any entity-based strong match can rescue them.
    if has_any(text, C.HARD_NOISE_PATTERNS):
        return False
    # Chinese-language sources are still collected, but the delivered report is
    # English-only by default (see config.INCLUDE_CJK_HEADLINES).
    if not C.INCLUDE_CJK_HEADLINES and _RX_CJK.search(title):
        return False
    if has_any(text, C.NOISE_PATTERNS) and not _RX_STRONG.search(text):
        return False
    strong = bool(_RX_STRONG.search(text)) or any(k in text for k in _CJK_STRONG)
    if strong:
        return True
    weak = len(set(_RX_WEAK.findall(text))) + sum(1 for k in _CJK_WEAK if k in text)
    return weak >= 2


def filter_relevant(items: list[Item]) -> tuple[list[Item], int]:
    kept = [it for it in items if is_relevant(it)]
    return kept, len(items) - len(kept)


# ------------------------------------------------------------ Dedupe and story clustering
def dedupe(items: list[Item]) -> list[Item]:
    groups: dict[str, list[Item]] = defaultdict(list)
    for it in items:
        groups[it.fp].append(it)
    merged: list[Item] = []
    for fp, group in groups.items():
        # Lead item: prefer official / paper / original reporting, then authority
        priority = {"arxiv": 4, "rss": 3, "hn": 2, "news": 1}
        group.sort(key=lambda x: (priority.get(x.source_type, 0), x.authority,
                                  len(x.summary)), reverse=True)
        rep = group[0]
        sources, urls = [], []
        for g in group:
            for s in g.sources:
                if s and s not in sources:
                    sources.append(s)
            if g.url and g.url not in urls:
                urls.append(g.url)
        summary = max((g.summary for g in group), key=len, default="")
        published = min((g.published for g in group if g.published), default="")
        rep.summary = summary
        rep.sources = sources
        rep.urls = urls
        rep.url = urls[0] if urls else rep.url
        rep.published = published
        rep.source_count = max(1, len(set(s for s in sources if s)))
        rep.engagement = max((g.engagement for g in group), default=0)
        rep.authority = max(g.authority for g in group)
        rep.region = rep.region if rep.region != "global" else next(
            (g.region for g in group if g.region != "global"), "global")
        rep.fp = fp
        merged.append(rep)
    return merged


_GENERIC_TOKENS = {
    "2025", "2026", "2027", "2028", "2029", "2030", "stock", "price", "news",
    "quote", "history", "inc", "ltd", "etf", "apply", "free", "best", "says",
    "said", "company", "could", "would", "into", "about", "after", "before",
    "what", "which", "their", "will", "this", "that", "more", "than", "with",
    "from", "artificial", "intelligence", "technology", "solutions", "global",
}


def _event_numbers(tokens: set[str]) -> set[str]:
    """Event-specific numbers (948 / 770 / 895...); exclude years like 2026/2027, which carry no signal."""
    out = set()
    for t in tokens:
        if not t.isdigit() or len(t) < 3:
            continue
        if len(t) == 4 and 1900 <= int(t) <= 2100:
            continue
        out.add(t)
    return out


def _similar(a: Item, b: Item) -> bool:
    ea, eb = set(a.entities), set(b.entities)
    shared = ea & eb
    hot_shared = len(shared & C.HOT_ENTITIES)
    ta, tb = a._tokens, b._tokens
    if not ta or not tb:
        jac, inter = 0.0, set()
    else:
        inter = ta & tb
        jac = len(inter) / len(ta | tb)
    shared_num = _event_numbers(ta) & _event_numbers(tb)
    if shared_num and (jac >= 0.14 or shared):
        return True
    if hot_shared >= 2 and jac >= 0.18:
        return True
    if len(shared) >= 2 and jac >= 0.24:
        return True
    if jac >= 0.46 and len(inter) >= 3:
        return True
    if len(shared) >= 1 and jac >= 0.34 and len(inter) >= 3:
        return True
    # Multiple distinctive long anchor tokens shared (common when outlets reword a headline)
    anchors = {t for t in inter if len(t) >= 6 and t not in _GENERIC_TOKENS}
    if len(anchors) >= 2 and jac >= 0.30:
        return True
    return False


def cluster(items: list[Item], max_pairs: int = 220000) -> list[list[Item]]:
    """Generate candidate pairs via entity + rare-token inverted indexes, avoiding full O(n2)."""
    n = len(items)
    for it in items:
        it._tokens = title_tokens(it.title)  # type: ignore[attr-defined]

    parent = list(range(n))
    size = [1] * n

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            if size[ra] + size[rb] > 24:   # prevent one cluster from swallowing the dataset
                return
            if size[ra] < size[rb]:
                ra, rb = rb, ra
            parent[rb] = ra
            size[ra] += size[rb]

    by_entity: dict[str, list[int]] = defaultdict(list)
    by_token: dict[str, list[int]] = defaultdict(list)
    for i, it in enumerate(items):
        for e in it.entities:
            by_entity[e].append(i)
        for t in it._tokens:
            by_token[t].append(i)

    pairs: set[tuple[int, int]] = set()
    for idxs in by_entity.values():
        if 1 < len(idxs) <= 120:
            for a in range(len(idxs)):
                for b in range(a + 1, len(idxs)):
                    pairs.add((idxs[a], idxs[b]))
                    if len(pairs) >= max_pairs:
                        break
            if len(pairs) >= max_pairs:
                break
    if len(pairs) < max_pairs:
        for tok, idxs in by_token.items():
            if len(tok) < 3 or len(idxs) > 60:
                continue
            for a in range(len(idxs)):
                for b in range(a + 1, len(idxs)):
                    pairs.add((idxs[a], idxs[b]))
                    if len(pairs) >= max_pairs:
                        break
                if len(pairs) >= max_pairs:
                    break
            if len(pairs) >= max_pairs:
                break

    for a, b in pairs:
        if _similar(items[a], items[b]):
            union(a, b)

    groups: dict[int, list[Item]] = defaultdict(list)
    for i, it in enumerate(items):
        groups[find(i)].append(it)

    # Anti-drift pruning: union-find can chain A~B, B~C and drag in unrelated C.
    # Anchor each cluster on its most authoritative item; anything not similar to the anchor is split out.
    final: list[list[Item]] = []
    for g in groups.values():
        if len(g) <= 1:
            final.append(g)
            continue
        anchor = max(g, key=lambda x: (x.authority, x.score))
        keep, stray = [], []
        for it in g:
            (keep if it is anchor or _similar(anchor, it) else stray).append(it)
        final.append(keep)
        final.extend([x] for x in stray)
    return final


# ------------------------------------------------------------ Historical memory
def load_history(path: str) -> dict:
    if os.path.exists(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return {"days": {}, "updated_at": ""}


def save_history(path: str, history: dict) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(history, f, ensure_ascii=False, indent=2)


def _past_entries(history: dict, report_date: str, lookback: int = 7):
    out = []
    for offset in range(1, lookback + 1):
        d = (parse_date(report_date + "T00:00:00+00:00") - timedelta(days=offset))
        key = d.strftime("%Y-%m-%d") if d else ""
        for e in history.get("days", {}).get(key, []):
            out.append((key, e))
    return out


def apply_memory(items: list[Item], history: dict, report_date: str) -> dict:
    """Tag new vs continuing, tracking depth, and rising-entity signals."""
    past = _past_entries(history, report_date)
    past_fps = {e.get("fp"): (d, e) for d, e in past if e.get("fp")}
    past_by_entity: dict[str, list[tuple[str, dict]]] = defaultdict(list)
    for d, e in past:
        for ent in e.get("entities", []):
            past_by_entity[ent].append((d, e))

    for it in items:
        exact = past_fps.get(it.fp)
        related = []
        for ent in it.entities:
            for d, e in past_by_entity.get(ent, [])[:6]:
                tok_jac = 0.0
                if e.get("title"):
                    t2 = title_tokens(e["title"])
                    t1 = title_tokens(it.title)
                    if t1 and t2:
                        tok_jac = len(t1 & t2) / len(t1 | t2)
                if tok_jac >= 0.55:
                    related.append((d, e))
        days = sorted({d for d, _ in ([exact] if exact else []) + related})
        it.prior_days = days
        it.is_new = not bool(days)
        it.days_tracked = 1 + len(days)
        it.first_seen = days[0] if days else report_date

    # Entity trend: today frequency vs 3-day baseline
    today_ent = Counter(e for it in items for e in it.entities)
    prev_ent = Counter()
    for d, e in past:
        if d >= (parse_date(report_date + "T00:00:00+00:00") - timedelta(days=4)).strftime("%Y-%m-%d"):
            for ent in e.get("entities", []):
                prev_ent[ent] += 1
    rising = []
    for ent, cnt in today_ent.items():
        base = prev_ent.get(ent, 0) / 3.0
        lift = cnt / max(base, 0.34)
        if cnt >= 2:
            rising.append({"entity": ent, "today": cnt, "baseline": round(base, 2),
                           "lift": round(lift, 2)})
    rising.sort(key=lambda x: (x["lift"], x["today"]), reverse=True)

    return {"past_entries": len(past), "rising_entities": rising[:12],
            "today_entity_counts": today_ent.most_common(20)}


def snapshot(items: list[Item]) -> list[dict]:
    return [{
        "fp": it.fp, "title": it.title, "entities": it.entities,
        "categories": it.categories, "score": round(it.score, 1),
        "sources": it.sources[:6],
    } for it in sorted(items, key=lambda x: -x.score)[:400]]


# ------------------------------------------------------------ Scoring and enrichment
def enrich(items: list[Item], meta: dict, memory: dict) -> list[Item]:
    end = parse_date(meta["window_end"]) or utcnow()
    start = parse_date(meta["window_start"]) or (end - timedelta(hours=30))
    span = max((end - start).total_seconds(), 1)

    for it in items:
        blob = f"{it.title} {it.summary}"
        it.entities = extract_entities(blob)
        it.categories = classify(blob)
        it.category = it.categories[0]
        it.signals, sig_strength = detect_signals(it.title)
        it.watch = has_any(blob, C.WATCH_KEYWORDS)
        it.risk = has_any(blob, C.RISK_KEYWORDS)

        dt = parse_date(it.published) if it.published else None
        if dt:
            age = max(0.0, min(1.0, (end - dt).total_seconds() / span))
            recency = 1.0 - age
        else:
            recency = 0.35

        parts = {
            "Source authority": it.authority * C.WEIGHTS["authority"],
            "Cross-source corroboration": min(it.source_count, 5) * C.WEIGHTS["corroboration"],
            "Key entities": len(set(it.entities) & C.HOT_ENTITIES) * C.WEIGHTS["entity"],
            "Event signals": min(sig_strength / 6.0, 8) * C.WEIGHTS["signal"],
            "Freshness": recency * C.WEIGHTS["recency"],
            "Community heat": min(1.0, math.log1p(max(it.engagement, 0)) / 6.0) * C.WEIGHTS["engagement"],
            "Novelty": C.WEIGHTS["novelty"] if it.is_new else 0.0,
            "Continuity": min(it.days_tracked - 1, 3) * C.WEIGHTS["continuity"],
        }
        raw = sum(parts.values())
        it.score = round(100 * (1 - math.exp(-raw / 85.0)), 1)
        it.score_parts = {k: round(v, 1) for k, v in parts.items()}

        if it.source_count >= 3 and it.authority >= 0.8:
            it.confidence = "High"
        elif it.source_count >= 2 or it.authority >= 0.88:
            it.confidence = "Medium-High"
        elif it.authority >= 0.7:
            it.confidence = "Medium"
        else:
            it.confidence = "Low"
    return items


def attach_clusters(items: list[Item]) -> dict[str, list[Item]]:
    groups = cluster(items)
    by_id: dict[str, list[Item]] = {}
    for g in groups:
        g.sort(key=lambda x: (-x.score, -x.authority))
        cid = g[0].fp
        # Cluster-level domain vote: keep multiple reports on one event in the same domain
        votes: Counter = Counter()
        for it in g:
            weight = 1.0 + it.score / 50.0
            if it.category != C.DEFAULT_CATEGORY:
                weight *= 1.6
            votes[it.category] += weight
        winner = votes.most_common(1)[0][0] if votes else C.DEFAULT_CATEGORY
        safety_hits = sum(1 for it in g if has_any(it.title, C.SAFETY_TITLE_TERMS))
        if safety_hits >= 2 and winner != "safety":
            winner = "safety"
        for it in g:
            it.cluster_id = cid
            it.cluster_size = len(g)
            it.category = winner
            it.categories = [winner] + [c for c in it.categories if c != winner][:2]
        by_id[cid] = g
    return by_id


def rescore_after_cluster(items: list[Item], by_id: dict[str, list[Item]]) -> list[Item]:
    """Second scoring pass: factor in how many independent sources cover the same storyline.

    This is the key "context understanding" step — a single report may be unremarkable,
    but when 5 outlets cover it from 5 angles it is far more likely to be the real change of the day.
    """
    for g in by_id.values():
        distinct_sources = {s for it in g for s in it.sources if s}
        bonus = min(len(g) - 1, 10) * 1.6 + min(len(distinct_sources) - 1, 10) * 1.8
        if bonus <= 0:
            continue
        for it in g:
            it.score = round(min(100.0, it.score + bonus), 1)
            it.score_parts["Story corroboration"] = round(bonus, 1)
    return items


def build_trends(items: list[Item], memory: dict, meta: dict) -> dict:
    cat_counter = Counter(it.category for it in items)
    region_counter = Counter(it.region for it in items)
    type_counter = Counter(it.source_type for it in items)
    entity_counter = Counter(e for it in items for e in it.entities)
    watch = [it for it in items if it.watch]
    risks = [it for it in items if it.risk]
    new_items = [it for it in items if it.is_new]
    tracked = [it for it in items if it.days_tracked > 1]
    return {
        "categories": [(C.CATEGORY_MAP[c]["label"], C.CATEGORY_MAP[c]["color"], n)
                       for c, n in cat_counter.most_common()],
        "regions": region_counter.most_common(),
        "channels": type_counter.most_common(),
        "top_entities": entity_counter.most_common(18),
        "rising_entities": memory.get("rising_entities", []),
        "watch_count": len(watch), "risk_count": len(risks),
        "new_count": len(new_items), "tracked_count": len(tracked),
        "avg_score": round(sum(i.score for i in items) / max(len(items), 1), 1),
        "max_score": max((i.score for i in items), default=0),
    }


# ================================================================
# 3D, VFX & TECH CONTEXT ENGINE
# ================================================================
def _compile_vfx_entities():
    table = []
    for canonical, aliases in C.VFX_ENTITIES.items():
        for alias in aliases:
            pattern = r"(?<![a-z0-9])" + re.escape(alias.lower()) + r"(?![a-z0-9])"
            table.append((canonical, re.compile(pattern, re.I)))
    return table


_VFX_ENTITY_RES = _compile_vfx_entities()
_VFX_RX_STRONG = re.compile(
    r"(?<![a-z0-9])(?:" + "|".join(sorted((re.escape(t) for t in C.VFX_CORE_STRONG), key=len, reverse=True)) + r")(?![a-z0-9])",
    re.I,
)
_VFX_RX_WEAK = re.compile(
    r"(?<![a-z0-9])(?:" + "|".join(sorted((re.escape(t) for t in C.VFX_CORE_WEAK), key=len, reverse=True)) + r")(?![a-z0-9])",
    re.I,
)
_VFX_BROAD_STRICT_IDS = {"cined", "provideocoalition", "nvidia_dev", "unity_blog"}


def is_vfx_relevant(it: Item) -> bool:
    """Relevance gate keeping 3D, VFX, Animation, Gen-Video & Compositing signal clean."""
    title = it.title or ""
    tlow = title.lower()
    if not title.strip():
        return False
    if not C.INCLUDE_CJK_HEADLINES and _RX_CJK.search(title):
        return False
    if has_any(tlow, C.HARD_NOISE_PATTERNS) or has_any(tlow, C.VFX_HARD_NOISE_PATTERNS):
        return False
    if has_any(tlow, C.NOISE_PATTERNS) and not _VFX_RX_STRONG.search(tlow):
        return False

    if it.source_type == "arxiv":
        blob = f"{title} {it.summary[:500]}".lower()
        if has_any(blob, ["autonomous driving", "lidar outlier", "medical imaging", "radiology",
                          "tumor", "clinical", "surgical", "pedestrian detection", "ego-vehicle"]):
            return False
        if "[cs.gr" in blob or "cs.gr," in blob or "cs.gr]" in blob:
            return True
        return bool(_VFX_RX_STRONG.search(blob))

    if it.source_type == "rss":
        if it.source_id in C.VFX_TRUSTED_RSS_IDS:
            return True
        blob = f"{title} {it.summary[:400]}".lower()
        if _VFX_RX_STRONG.search(blob):
            return True
        if it.source_id in _VFX_BROAD_STRICT_IDS:
            return False
        weak = {m.lower() for m in _VFX_RX_WEAK.findall(tlow)}
        return len(weak) >= 2

    # Google News & Hacker News: require title-level strong match or >=2 distinct weak cues
    if _VFX_RX_STRONG.search(tlow):
        return True
    weak = {m.lower() for m in _VFX_RX_WEAK.findall(tlow)}
    return len(weak) >= 2


def filter_vfx_relevant(items: list[Item]) -> tuple[list[Item], int]:
    kept = [it for it in items if is_vfx_relevant(it)]
    return kept, len(items) - len(kept)


def extract_vfx_crossovers(global_items: list[Item]) -> list[Item]:
    """Pull 3D/VFX/Video/Neural-Render frontier headlines from Global Tech without mutating them."""
    out: list[Item] = []
    for it in global_items:
        title = it.title or ""
        tlow = title.lower()
        if not C.INCLUDE_CJK_HEADLINES and _RX_CJK.search(title):
            continue
        if has_any(tlow, C.HARD_NOISE_PATTERNS) or has_any(tlow, C.VFX_HARD_NOISE_PATTERNS):
            continue
        if _VFX_RX_STRONG.search(tlow):
            clone = replace(
                it,
                stream="vfx3d",
                sources=list(it.sources),
                urls=list(it.urls),
                categories=[],
                category="",
                entities=[],
                signals=[],
                score=0.0,
                score_parts={},
                prior_days=[],
                pipeline_stage="",
                maturity="",
            )
            out.append(clone)
    return out


def extract_vfx_entities(text: str) -> list[str]:
    if not text:
        return []
    found = set()
    for canonical, rx in _VFX_ENTITY_RES:
        if rx.search(text):
            found.add(canonical)
    return sorted(found)


def classify_vfx(text: str) -> tuple[str, list[str]]:
    low = (text or "").lower()
    scores = []
    for cat in C.VFX_CATEGORIES:
        s = sum(1 for kw in cat["kw"] if kw in low)
        s += sum(1 for kw in cat["kw"] if len(kw) > 9 and kw in low)
        scores.append((s, cat["id"]))
    scores.sort(reverse=True)
    primary = scores[0][1] if scores[0][0] > 0 else C.VFX_DEFAULT_CATEGORY
    secondary = [cid for s, cid in scores[1:3] if s > 0]
    return primary, [primary] + secondary


_CAT_TO_STAGE = {
    "geometry3d": "assets",
    "vfx_sim": "lighting",
    "animation": "animation",
    "gen_media": "previs",
    "compositing": "compositing",
    "pipeline_dcc": "delivery_pipeline",
}


def assign_pipeline_stage(text: str, category: str) -> str:
    low = (text or "").lower()
    best_id, best_hits = "", 0
    for st in C.VFX_PIPELINE_STAGES:
        hits = sum(2 if len(k) > 8 else 1 for k in st["kw"] if k in low)
        if hits > best_hits:
            best_hits = hits
            best_id = st["id"]
    return best_id if best_hits > 0 else _CAT_TO_STAGE.get(category, "delivery_pipeline")


def assign_maturity(it: Item, blob: str) -> str:
    low = (blob or "").lower()
    if it.source_type == "arxiv":
        return "Research Frontier"
    if any(k in low for k in ("arxiv", "preprint", "paper", "researchers", "prototype",
                              "benchmark", "proof of concept", "siggraph paper")):
        return "Research Frontier"
    if any(k in low for k in ("early access", "beta", "preview", "experimental", "alpha",
                              "upcoming", "roadmap", "wip", "research preview")):
        return "DCC Beta / Early Access"
    if any(k in low for k in ("released", "available now", "ships", "update", "v2", "v3",
                              "v4", "v5", "plugin", "extension", "open source", "open-source",
                              "open weights", "production", "integrates", "workflow", "adds")):
        return "Production Ready"
    return "DCC Beta / Early Access"


def enrich_vfx(items: list[Item], meta: dict, memory: dict) -> list[Item]:
    end = parse_date(meta["window_end"]) or utcnow()
    start = parse_date(meta["window_start"]) or (end - timedelta(hours=C.VFX_DEFAULT_HOURS))
    span = max((end - start).total_seconds(), 1)

    for it in items:
        blob = f"{it.title} {it.summary}"
        it.entities = extract_vfx_entities(blob)
        it.categories = classify_vfx(blob)
        it.category = it.categories[0]
        it.pipeline_stage = assign_pipeline_stage(blob, it.category)
        it.maturity = assign_maturity(it, blob)
        it.signals, sig_strength = detect_signals(it.title)
        it.watch = has_any(blob, C.WATCH_KEYWORDS)
        it.risk = has_any(blob, C.RISK_KEYWORDS)

        dt = parse_date(it.published) if it.published else None
        if dt:
            age = max(0.0, min(1.0, (end - dt).total_seconds() / span))
            recency = 1.0 - age
        else:
            recency = 0.35

        parts = {
            "Source authority": it.authority * C.WEIGHTS["authority"],
            "Cross-source corroboration": min(it.source_count, 5) * C.WEIGHTS["corroboration"],
            "Studio tools & labs": len(set(it.entities) & C.VFX_HOT_ENTITIES) * C.WEIGHTS["entity"],
            "Event signals": min(sig_strength / 6.0, 8) * C.WEIGHTS["signal"],
            "Freshness": recency * C.WEIGHTS["recency"],
            "Community heat": min(1.0, math.log1p(max(it.engagement, 0)) / 6.0) * C.WEIGHTS["engagement"],
            "Novelty": C.WEIGHTS["novelty"] if it.is_new else 0.0,
            "Continuity": min(it.days_tracked - 1, 3) * C.WEIGHTS["continuity"],
        }
        raw = sum(parts.values())
        it.score = round(100 * (1 - math.exp(-raw / 82.0)), 1)
        it.score_parts = {k: round(v, 1) for k, v in parts.items()}

        if it.source_count >= 3 and it.authority >= 0.8:
            it.confidence = "High"
        elif it.source_count >= 2 or it.authority >= 0.88:
            it.confidence = "Medium-High"
        elif it.authority >= 0.7:
            it.confidence = "Medium"
        else:
            it.confidence = "Low"
    return items


def attach_vfx_clusters(items: list[Item]) -> dict[str, list[Item]]:
    groups = cluster(items)
    by_id: dict[str, list[Item]] = {}
    for g in groups:
        g.sort(key=lambda x: (-x.score, -x.authority))
        cid = g[0].fp
        votes: Counter = Counter()
        for it in g:
            weight = 1.0 + it.score / 50.0
            if it.category != C.VFX_DEFAULT_CATEGORY:
                weight *= 1.5
            votes[it.category] += weight
        winner = votes.most_common(1)[0][0] if votes else C.VFX_DEFAULT_CATEGORY
        for it in g:
            it.cluster_id = cid
            it.cluster_size = len(g)
            it.category = winner
            it.categories = [winner] + [c for c in it.categories if c != winner][:2]
        by_id[cid] = g
    return by_id


def build_vfx_trends(items: list[Item], memory: dict, meta: dict) -> dict:
    cat_counter = Counter(it.category for it in items)
    cat_channels: dict[str, Counter] = defaultdict(Counter)
    for it in items:
        cat_channels[it.category][it.source_type] += 1

    categories = []
    for cat in C.VFX_CATEGORIES:
        cid = cat["id"]
        total = cat_counter.get(cid, 0)
        ch = cat_channels.get(cid, Counter())
        categories.append((
            cid,
            cat["label"],
            cat["color"],
            total,
            {
                "rss": ch.get("rss", 0),
                "news": ch.get("news", 0),
                "arxiv": ch.get("arxiv", 0),
                "hn": ch.get("hn", 0),
            },
        ))
    categories.sort(key=lambda x: -x[3])

    # 7-day daily signal velocity (Industry Press/News/HN vs arXiv Research)
    end_dt = parse_date(meta.get("window_end")) or utcnow()
    day_keys = [(end_dt - timedelta(days=offset)).strftime("%Y-%m-%d") for offset in range(6, -1, -1)]
    ind_by_day: Counter = Counter()
    res_by_day: Counter = Counter()
    for it in items:
        dt = parse_date(it.published) if it.published else None
        if not dt:
            continue
        dk = dt.strftime("%Y-%m-%d")
        if dk in day_keys:
            if it.source_type == "arxiv":
                res_by_day[dk] += 1
            else:
                ind_by_day[dk] += 1
    daily_series = []
    for dk in day_keys:
        dt = parse_date(dk + "T00:00:00+00:00")
        lbl = dt.strftime("%b %d") if dt else dk[5:]
        daily_series.append({
            "date": dk,
            "label": lbl,
            "industry": ind_by_day.get(dk, 0),
            "research": res_by_day.get(dk, 0),
        })

    # Top entities with average importance score
    ent_scores: dict[str, list[float]] = defaultdict(list)
    for it in items:
        for e in it.entities:
            ent_scores[e].append(it.score)
    top_entities = []
    for ent, scs in ent_scores.items():
        top_entities.append({
            "entity": ent,
            "count": len(scs),
            "avg_score": round(sum(scs) / len(scs), 1),
        })
    top_entities.sort(key=lambda x: (-x["count"], -x["avg_score"], x["entity"]))
    top_entities = top_entities[:12]

    # Maturity distribution
    mat_counts = Counter(it.maturity or "DCC Beta / Early Access" for it in items)
    maturity_counts = {
        "Production Ready": mat_counts.get("Production Ready", 0),
        "DCC Beta / Early Access": mat_counts.get("DCC Beta / Early Access", 0),
        "Research Frontier": mat_counts.get("Research Frontier", 0),
    }

    # Live hit counts for the 12 Readiness Quadrant nodes
    radar_hits = {}
    sorted_items = sorted(items, key=lambda x: -x.score)
    for cap in C.VFX_RADAR_CAPABILITIES:
        matched = []
        kws = cap["kw"]
        for it in sorted_items:
            blob = f"{it.title} {it.summary[:300]}".lower()
            if any(k in blob for k in kws):
                matched.append(it)
        radar_hits[cap["id"]] = {
            "count": len(matched),
            "top_titles": [{"title": m.title, "url": m.url, "score": m.score} for m in matched[:3]],
        }

    # Live items grouped by the 7 pipeline stages
    stage_items = {}
    for st in C.VFX_PIPELINE_STAGES:
        sid = st["id"]
        matched = [it for it in sorted_items if it.pipeline_stage == sid]
        stage_items[sid] = [
            {
                "title": m.title,
                "url": m.url,
                "score": m.score,
                "maturity": m.maturity,
                "sources": m.sources[:2],
            }
            for m in matched[:5]
        ]

    region_counter = Counter(it.region for it in items)
    type_counter = Counter(it.source_type for it in items)
    watch = [it for it in items if it.watch]
    risks = [it for it in items if it.risk]
    new_items = [it for it in items if it.is_new]
    tracked = [it for it in items if it.days_tracked > 1]

    return {
        "categories": categories,
        "daily_series": daily_series,
        "top_entities": top_entities,
        "maturity_counts": maturity_counts,
        "radar_hits": radar_hits,
        "stage_items": stage_items,
        "regions": region_counter.most_common(),
        "channels": type_counter.most_common(),
        "rising_entities": memory.get("rising_entities", []),
        "watch_count": len(watch),
        "risk_count": len(risks),
        "new_count": len(new_items),
        "tracked_count": len(tracked),
        "avg_score": round(sum(i.score for i in items) / max(len(items), 1), 1),
        "max_score": max((i.score for i in items), default=0),
    }

