# -*- coding: utf-8 -*-
"""Analysis layer: turn structured items into reviewable intelligence.

Produces: executive summary, deep assessment of top stories, domain landscape,
research frontier, community pulse, trend signals, watchlist, risk signals, plus
injectable editorial deep-research briefs.

Every "assessment" string is a rule-driven analytical judgement and is kept
strictly separate from sourced "facts".
"""
from __future__ import annotations

import json
import os
import re
from collections import defaultdict

from . import config as C
from .model import Item, clean_text

_NUM_RE = re.compile(
    r"(?:US\$|\$|¥|RMB|£|€)?\s?\d[\d,.]*\s?"
    r"(?:trillion|billion|million|thousand|%|percent|bps|GW|MW|TB|GB|B|M|T|"
    r"b|m|tokens?|parameters?|params?|hours?|days?|亿|万亿|万|参数|倍|次|家|个|款|条|年|月|日)"
    r"(?:\s?(?:per|/)\s?\w+)?",
    re.I,
)

CATEGORY_WHY = {
    "models": "Model scale, context length, openness and pricing directly reset the selection and cost "
              "curve for downstream applications. Separate vendor-reported benchmarks from third-party "
              "reproduction, and track licence terms and switching costs.",
    "research": "Mechanistic findings at paper level typically lead product by 6–18 months and are a "
                "leading indicator of the next capability jump. Preprints are not peer-reviewed, "
                "however, so conclusions need reproduction before they are acted on.",
    "opensource": "Open weights moves competition from 'can the model be used' to 'who owns the "
                  "ecosystem and distribution'. Derivative-model counts, download volume and licence "
                  "limits say more about long-term influence than parameter count.",
    "products": "Product-side changes decide whether capability converts into real usage and revenue. "
                "Watch availability, pricing, defaults and retention signals rather than launch-day demos.",
    "infra": "Compute, power and data centres are the physical constraint on this cycle of AI expansion. "
             "Capex, grid connections and local opposition usually set the industry's pace earlier "
             "than model iterations do.",
    "business": "Funding, revenue and M&A data test the quality of commercialisation. Split growth rate, "
                "gross margin, committed spend and one-off accounting items, and watch for circular "
                "deals and related-party definitions.",
    "policy": "Whoever sets the rules defines the boundary of data, training and deployment. Voluntary "
              "standards and binding law differ enormously in enforceability — track effective dates, "
              "scope and enforcement cases.",
    "safety": "Autonomous agents have shown scale advantages in vulnerability discovery, changing the "
              "cost structure of attack and defence. Coordinated disclosure, patch cadence and "
              "liability are the most practical short-term watch points.",
    "robotics": "Embodied AI connects model capability to the physical world. Open body-agnostic models "
                "and cross-form reuse lower hardware development costs, but safety validation and "
                "real-world data loops remain the bottleneck.",
    "industry": "Industry-side data reveals true AI penetration. Inference volume, deployed scenario "
                "counts and productivity metrics say more about delivered value than 'adoption rate'.",
}

CATEGORY_IMPLICATION = {
    "models": ["Near term: re-baseline current model selection and API costs",
               "Medium term: track third-party benchmark reproduction and real-task performance",
               "Long term: assess whether a new open-weight de facto standard is forming"],
    "research": ["Near term: add the finding to the tech radar with a reproducibility note",
                 "Medium term: watch whether engines/frameworks absorb it quickly",
                 "Long term: assess the impact on training paradigms and compute demand"],
    "opensource": ["Near term: verify commercial licence terms and deployment cost",
                   "Medium term: track derivative models, fine-tuning ecosystem and community activity",
                   "Long term: judge whether it can become a regional or industry substrate"],
    "products": ["Near term: confirm availability, pricing and data boundaries",
                 "Medium term: observe real usage and retention",
                 "Long term: evaluate substitution or lock-in against existing toolchains"],
    "infra": ["Near term: check power / grid / permitting constraints",
              "Medium term: track capex and debt cost",
              "Long term: assess whether compute supply becomes the growth ceiling"],
    "business": ["Near term: separate revenue quality from one-off items",
                 "Medium term: track committed spend against cash flow",
                 "Long term: judge whether valuation implies unsustainable growth assumptions"],
    "policy": ["Near term: confirm the effective timetable and who is covered",
               "Medium term: track first enforcement / compliance cases",
               "Long term: assess impact on data access and model capability"],
    "safety": ["Near term: review your own exposure and patch window",
               "Medium term: track coordinated disclosure mechanics",
               "Long term: evaluate how automated attack/defence reshapes security budgets"],
    "robotics": ["Near term: verify which robot bodies the open model supports",
                 "Medium term: track deployed scenario count and data feedback",
                 "Long term: assess whether a general embodied substrate can emerge"],
    "industry": ["Near term: identify high-value deployment scenarios",
                 "Medium term: track inference volume / unit-cost movement",
                 "Long term: assess effects on org structure and job definitions"],
}


def extract_numbers(texts: list[str], limit: int = 8) -> list[str]:
    seen, out = set(), []
    for t in texts:
        for m in _NUM_RE.findall(clean_text(t, 3000)):
            v = m.strip(" ,.")
            if len(v) > 3 and v.lower() not in seen and not re.fullmatch(r"\d+", v):
                seen.add(v.lower())
                out.append(v)
                if len(out) >= limit:
                    return out
    return out


def _merged_facts(group: list[Item], limit: int = 4) -> list[str]:
    """Pull non-duplicate fact sentences out of the cluster members' summaries."""
    sentences: list[str] = []
    seen = set()
    for it in sorted(group, key=lambda x: (-x.authority, -len(x.summary))):
        for s in re.split(r"(?<=[。.!?])\s+|\s*[；;]\s*", clean_text(it.summary, 2000)):
            s = s.strip()
            if len(s) < 25 or len(s) > 320:
                continue
            key = re.sub(r"\W+", "", s.lower())[:60]
            if key in seen:
                continue
            seen.add(key)
            sentences.append(s)
            if len(sentences) >= limit:
                return sentences
    return sentences


def _strip_publisher(sentence: str, sources: list[str]) -> str:
    """Google News descriptions often append the outlet name to the title; remove it."""
    s = sentence.strip().rstrip(" .|·")
    for _ in range(2):
        for name in sorted((x for x in sources if x), key=len, reverse=True):
            low, nl = s.lower(), name.lower()
            if len(nl) >= 3 and low.endswith(nl):
                s = s[: -len(nl)].strip().rstrip(" .|·-")
                break
        else:
            break
    return s


def _context_line(it: Item) -> str:
    if not it.is_new:
        days = ", ".join(it.prior_days[-4:])
        return (f"This is not a first sighting: it entered monitoring on {days}, making this day "
                f"{it.days_tracked} of continuous coverage. Read it as an increment on previous "
                f"briefings rather than a fresh event.")
    return ("First sighting in this monitoring window — no historical thread to compare against. "
            "Put it on the watchlist and confirm over the next 2–3 days whether it is picked up "
            "by multiple independent sources or disproved.")


def _related_editorial(story_blob: str, editorial: dict) -> list[str]:
    low = story_blob.lower()
    matched = []
    for d in editorial.get("deep_dives", []):
        # Distinctive entity terms weigh more; a single generic word (ipo / policy)
        # is not enough to establish a link.
        hits = sum(2 if len(k) >= 6 else 1
                   for k in d.get("match", []) if k.lower() in low)
        if hits >= 2:
            matched.append((hits, d.get("title", "")))
    matched.sort(reverse=True)
    return [t for _, t in matched[:2]]


def build_top_stories(by_id: dict[str, list[Item]], meta: dict,
                      editorial: dict | None = None, limit: int = 8) -> list[dict]:
    groups = sorted(by_id.values(), key=lambda g: (-max(x.score for x in g), -len(g)))
    stories = []
    for g in groups[:limit]:
        lead = g[0]
        sources, urls = [], []
        for it in g:
            for s in it.sources:
                if s and s not in sources:
                    sources.append(s)
            for u in it.urls[:1]:
                if u and u not in urls:
                    urls.append(u)
        facts = [_strip_publisher(f, sources) for f in _merged_facts(g)]
        facts = [f for f in facts if len(f) >= 20]
        numbers = extract_numbers([lead.title] + [i.summary for i in g] + facts)
        cat = lead.category
        stories.append({
            "headline": lead.title,
            "category": cat,
            "category_label": C.CATEGORY_MAP.get(cat, C.CATEGORY_MAP[C.DEFAULT_CATEGORY])["label"],
            "color": C.CATEGORY_MAP.get(cat, C.CATEGORY_MAP[C.DEFAULT_CATEGORY])["color"],
            "score": round(max(x.score for x in g), 1),
            "confidence": lead.confidence,
            "source_count": len(set(sources)),
            "sources": sources[:12],
            "urls": urls[:8],
            "entities": sorted({e for i in g for e in i.entities})[:14],
            "facts": facts,
            "numbers": numbers,
            "signals": sorted({s for i in g for s in i.signals})[:12],
            "context": _context_line(lead),
            "why_it_matters": CATEGORY_WHY.get(cat, CATEGORY_WHY[C.DEFAULT_CATEGORY]),
            "implications": CATEGORY_IMPLICATION.get(cat, CATEGORY_IMPLICATION[C.DEFAULT_CATEGORY]),
            "is_new": lead.is_new,
            "days_tracked": lead.days_tracked,
            "variants": [i.title for i in g[1:6]],
            "cluster_size": len(g),
            "published": lead.published,
            "score_breakdown": lead.score_parts,
            "related_editorial": _related_editorial(
                " ".join([lead.title] + [i.title for i in g[1:6]] +
                         lead.entities + numbers), editorial or {}),
        })
    return stories


def build_sections(items: list[Item], top_urls: set[str]) -> list[dict]:
    by_cat: dict[str, list[Item]] = defaultdict(list)
    for it in items:
        by_cat[it.category].append(it)
    sections = []
    for cat in C.CATEGORIES:
        group = sorted(by_cat.get(cat["id"], []), key=lambda x: -x.score)
        if not group:
            continue
        sections.append({
            "id": cat["id"], "label": cat["label"], "color": cat["color"],
            "count": len(group),
            "items": [{
                "title": i.title, "url": i.url, "sources": i.sources[:4],
                "score": i.score, "confidence": i.confidence,
                "published": i.published, "is_new": i.is_new,
                "entities": i.entities[:6], "numbers": extract_numbers([i.title, i.summary], 3),
                "in_top": i.url in top_urls,
            } for i in group[:14]],
        })
    sections.sort(key=lambda s: -s["count"])
    return sections


def load_editorial(path: str) -> dict:
    if path and os.path.exists(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {}
    return {}


def build_analysis(items: list[Item], by_id: dict, trends: dict, meta: dict,
                   memory: dict, editorial: dict) -> dict:
    stories = build_top_stories(by_id, meta, editorial)
    top_urls = {u for s in stories for u in s["urls"]}
    sections = build_sections(items, top_urls)

    research = sorted([i for i in items if i.source_type == "arxiv"],
                      key=lambda x: -x.score)[:15]
    community = sorted([i for i in items if i.source_type == "hn"],
                       key=lambda x: -x.engagement)[:15]
    watchlist = sorted([i for i in items if i.watch], key=lambda x: -x.score)[:12]
    risks = sorted([i for i in items if i.risk], key=lambda x: -x.score)[:12]

    top_cats = trends["categories"][:3]
    summary_bits = [
        f"Coverage window {meta['window_start'][:16].replace('T', ' ')} — "
        f"{meta['window_end'][:16].replace('T', ' ')} UTC: {meta['raw_total']} raw signals "
        f"consolidated into {len(items)} unique events across {len(by_id)} story clusters.",
        f"{trends['new_count']} first sightings, {trends['tracked_count']} continuing stories; "
        f"average importance {trends['avg_score']}, peak {trends['max_score']}.",
    ]
    if top_cats:
        summary_bits.append("Today's heat is concentrated in " +
                            ", ".join(f"{c[0]} ({c[2]})" for c in top_cats) + ".")
    if stories:
        summary_bits.append(f"Lead story: \"{stories[0]['headline'][:70]}\", corroborated by "
                            f"{stories[0]['source_count']} independent sources, "
                            f"confidence {stories[0]['confidence']}.")
    if trends["rising_entities"]:
        summary_bits.append("Rising entities: " + ", ".join(
            f"{r['entity']} (×{r['lift']})" for r in trends["rising_entities"][:5]) + ".")
    if editorial.get("brief"):
        summary_bits.append("Deep research: " + editorial["brief"])

    return {
        "generated_at": meta["window_end"],
        "report_date": meta.get("report_date", meta["window_end"][:10]),
        "meta": meta,
        "stats": {
            "raw": meta["raw_total"], "unique": len(items), "clusters": len(by_id),
            "channels": meta["by_channel"], "sources": len({s for i in items for s in i.sources}),
            "new": trends["new_count"], "tracked": trends["tracked_count"],
            "watch": trends["watch_count"], "risk": trends["risk_count"],
        },
        "executive_summary": summary_bits,
        "top_stories": stories,
        "sections": sections,
        "research": [{"title": i.title, "url": i.url, "summary": i.summary[:420],
                      "published": i.published, "sources": i.sources[:3], "entities": i.entities[:6]}
                     for i in research],
        "community": [{"title": i.title, "url": i.url, "engagement": i.engagement,
                       "entities": i.entities[:5], "published": i.published} for i in community],
        "trends": trends,
        "watchlist": [{"title": i.title, "url": i.url, "sources": i.sources[:3],
                       "score": i.score, "entities": i.entities[:5]} for i in watchlist],
        "risks": [{"title": i.title, "url": i.url, "sources": i.sources[:3],
                   "score": i.score, "entities": i.entities[:5]} for i in risks],
        "editorial": editorial,
        "all_items": [i.to_dict() for i in sorted(items, key=lambda x: -x.score)],
    }


# ================================================================
# 3D, VFX & TECH STUDIO ANALYSIS LAYER
# ================================================================
VFX_CATEGORY_WHY = {
    "geometry3d": "Neural 3D generation and 3D Gaussian Splatting compress environment capture and proxy blocking from days to minutes. Production teams must still separate watertight, quad-ready hero topology from fast background splats or delighting-required textures.",
    "vfx_sim": "Neural rendering, denoiser upgrades, and physics surrogates cut costly path-tracing and Houdini simulation turnarounds. Always validate temporal stability on fine hair, volumes, and specular motion blur before replacing deterministic solvers.",
    "animation": "Markerless mocap and audio-driven facial synthesis eliminate setup overhead for previs, crowds, and dubbing. Senior animators remain essential for weight transfer, eye-line saccades, and subtle acting subtext.",
    "gen_media": "Controllable generative video, 4K editing, and persistent 3D world models transform pitchvis and art-department exploration. Studio adoption hinges on ControlNet/depth locking, ACES/EXR color parity, and clean training provenance.",
    "compositing": "Shot-trained ML (Nuke CopyCat), SAM 2 temporal mattes, and neural relighting deliver the fastest daily ROI in VFX. Enforce 32-bit linear ACEScg workflows and film-grain re-synthesis so AI passes never clamp highlights.",
    "pipeline_dcc": "OpenUSD, MaterialX, local GPU inference queues, and C2PA provenance determine whether AI features scale safely across multi-DCC pipelines without breaking TPN security or Python/CUDA workstation environments.",
}

VFX_CATEGORY_IMPLICATION = {
    "geometry3d": [
        "Artist: Test auto-retopo and PBR delighting workflows on background set dressing before bringing generated assets near hero cameras.",
        "Supervisor: Enforce strict Tier-1/Tier-2/Tier-3 asset QA rules separating hero quad assets from AI/3DGS set extensions.",
        "Tech Head: Add automated USD geometry, UV, and linear PBR range checks at asset publish.",
    ],
    "vfx_sim": [
        "Artist: Use AI viewport denoising and ML deformers to speed interactive lookdev and FX iteration cycles.",
        "Supervisor: Inspect frame-to-frame AOV consistency on hair, dust, and fire to avoid denoiser boiling.",
        "Tech Head: Benchmark OptiX/OIDN render-sample savings and VRAM budgets across shared render-farm nodes.",
    ],
    "animation": [
        "Artist: Treat markerless mocap and Audio2Face solves as a fast blocking foundation, then refine arcs and contact locks by hand.",
        "Supervisor: Require strict foot-pinning, jaw-cavity, and eye-line checks during animation dailies.",
        "Tech Head: Standardize USD Skel bone hierarchies and FACS blendshape naming across Maya, Unreal, and Houdini.",
    ],
    "gen_media": [
        "Artist: Drive diffusion/video nodes with Blender or Unreal depth/normal/camera passes inside ComfyUI for predictable framing.",
        "Supervisor: Scope gen-video to previs, mood exploration, and distant atmosphere plates; verify shot continuity rigorously.",
        "Tech Head: Host vetted open-weight models on internal studio GPUs with C2PA provenance tracking and zero public plate uploads.",
    ],
    "compositing": [
        "Artist: Train shot-specific CopyCat models on 5-15 painted hero frames and always re-apply original plate grain.",
        "Supervisor: Review AI cleanplates and mattes with +/- 3 stop exposure wipes to confirm 32-bit float dynamic range.",
        "Tech Head: Package approved ONNX/CatFiles inside OCIO lin-to-log Nuke gizmos for reproducible farm execution.",
    ],
    "pipeline_dcc": [
        "Artist: Publish cleanly to studio USD/shot-tracker schemas so cross-department AI outputs remain non-destructive.",
        "Supervisor: Track AI tool usage and provenance per shot inside ShotGrid/Flow/Kitsu for client E&O sign-off.",
        "Tech Head: Isolate conflicting PyTorch/CUDA DCC dependencies via Rez or containers and enforce TPN content isolation.",
    ],
}

VFX_ROLE_INSIGHTS = {
    "geometry3d": {
        "artist": "Ideal for Tier-2/3 props, kitbashing & 3DGS location scouting; delight baked shadows and retopologize before deformation.",
        "supervisor": "Separate 3DGS set extensions from relightable hero CG; audit albedo/roughness separation in lookdev turntables.",
        "tech_head": "Implement OpenUSD + compressed splat schemas and automated manifold/texel-density validation on ingest.",
    },
    "vfx_sim": {
        "artist": "Lean on AI viewport denoisers and ML cloth/muscle surrogates to preview faster between supervisor dailies.",
        "supervisor": "Guard against temporal boiling in denoised volumes/hair; keep hero pyro and destruction deterministic.",
        "tech_head": "Profile OptiX/OIDN farm speedup vs VRAM cost of neural physics/fVDB nodes on hybrid CPU/GPU queues.",
    },
    "animation": {
        "artist": "Accelerate first-pass blocking with markerless video mocap and Audio2Face, then polish timing arcs and eye darts.",
        "supervisor": "Validate ground contact locking, silhouette weight, and emotional subtlety on hero close-ups.",
        "tech_head": "Lock USD Skel and 52-shape ARKit/FACS rig templates so AI mocap/facial streams swap cleanly across DCCs.",
    },
    "gen_media": {
        "artist": "Anchor gen-video and FLUX iterations to Unreal/Blender depth, Canny, and camera passes via ComfyUI.",
        "supervisor": "Deploy decisively in pitchvis/previs and background plates; prohibit unvetted gen-pixels in hero shots.",
        "tech_head": "Run open-weight video/image models on internal GPU nodes; attach C2PA provenance and legal model whitelists.",
    },
    "compositing": {
        "artist": "Use CopyCat + SAM 2 mattes for tricky motion-blur roto and cleanup, always preserving plate grain and edge alpha.",
        "supervisor": "Enforce 32-bit float ACEScg verification — reject 8-bit clamped highlights or hallucinated grain patterns.",
        "tech_head": "Wrap local ONNX/CatFile weights in OCIO color-managed Nuke gizmos synced to Deadline/OpenCue.",
    },
    "pipeline_dcc": {
        "artist": "Keep local studio workflows non-destructive with clean USD/EXR versioning and never upload NDA plates externally.",
        "supervisor": "Maintain transparent shot-level AI disclosure tags in ShotGrid/Kitsu for studio & streaming compliance.",
        "tech_head": "Unify Houdini/Blender/Unreal/Nuke via OpenUSD + MaterialX, containerized CUDA runtimes, and TPN-compliant storage.",
    },
}


def _related_vfx_dossier(story_blob: str, dossiers_doc: dict) -> list[str]:
    low = story_blob.lower()
    matched = []
    for d in dossiers_doc.get("dossiers", []):
        hits = sum(2 if len(k) >= 6 else 1 for k in d.get("match", []) if k.lower() in low)
        if hits >= 2:
            matched.append((hits, d.get("title", "")))
    matched.sort(reverse=True)
    return [t for _, t in matched[:2]]


def build_vfx_top_stories(by_id: dict[str, list[Item]], meta: dict,
                          dossiers_doc: dict | None = None, limit: int = 10) -> list[dict]:
    groups = sorted(by_id.values(), key=lambda g: (-max(x.score for x in g), -len(g)))
    selected: list[list[Item]] = []
    arxiv_only = 0
    deferred: list[list[Item]] = []
    for g in groups:
        is_arxiv_only = all(x.source_type == "arxiv" for x in g)
        if is_arxiv_only and arxiv_only >= 4:
            deferred.append(g)
            continue
        if is_arxiv_only:
            arxiv_only += 1
        selected.append(g)
        if len(selected) >= limit:
            break
    for g in deferred:
        if len(selected) >= limit:
            break
        selected.append(g)

    stage_map = {st["id"]: st for st in C.VFX_PIPELINE_STAGES}
    stories = []
    for g in selected:
        lead = g[0]
        sources, urls = [], []
        for it in g:
            for s in it.sources:
                if s and s not in sources:
                    sources.append(s)
            for u in it.urls[:1]:
                if u and u not in urls:
                    urls.append(u)
        facts = [_strip_publisher(f, sources) for f in _merged_facts(g)]
        facts = [f for f in facts if len(f) >= 20]
        numbers = extract_numbers([lead.title] + [i.summary for i in g] + facts)
        cat = lead.category if lead.category in C.VFX_CATEGORY_MAP else C.VFX_DEFAULT_CATEGORY
        cat_obj = C.VFX_CATEGORY_MAP[cat]
        stage_obj = stage_map.get(lead.pipeline_stage, C.VFX_PIPELINE_STAGES[-1])
        role_notes = VFX_ROLE_INSIGHTS.get(cat, VFX_ROLE_INSIGHTS["pipeline_dcc"])
        stories.append({
            "headline": lead.title,
            "category": cat,
            "category_label": cat_obj["label"],
            "color": cat_obj["color"],
            "pipeline_stage": lead.pipeline_stage or stage_obj["id"],
            "pipeline_label": stage_obj["short"],
            "maturity": lead.maturity or "DCC Beta / Early Access",
            "score": round(max(x.score for x in g), 1),
            "confidence": lead.confidence,
            "source_count": len(set(sources)),
            "sources": sources[:12],
            "urls": urls[:8],
            "entities": sorted({e for i in g for e in i.entities})[:12],
            "facts": facts,
            "numbers": numbers,
            "signals": sorted({s for i in g for s in i.signals})[:10],
            "context": _context_line(lead),
            "why_it_matters": VFX_CATEGORY_WHY.get(cat, VFX_CATEGORY_WHY[C.VFX_DEFAULT_CATEGORY]),
            "implications": VFX_CATEGORY_IMPLICATION.get(cat, VFX_CATEGORY_IMPLICATION[C.VFX_DEFAULT_CATEGORY]),
            "role_notes": role_notes,
            "is_new": lead.is_new,
            "days_tracked": lead.days_tracked,
            "variants": [i.title for i in g[1:5]],
            "cluster_size": len(g),
            "published": lead.published,
            "score_breakdown": lead.score_parts,
            "related_dossier": _related_vfx_dossier(
                " ".join([lead.title] + [i.title for i in g[1:5]] + lead.entities + facts),
                dossiers_doc or {},
            ),
        })
    return stories


def build_vfx_sections(items: list[Item], top_urls: set[str]) -> list[dict]:
    by_cat: dict[str, list[Item]] = defaultdict(list)
    for it in items:
        cid = it.category if it.category in C.VFX_CATEGORY_MAP else C.VFX_DEFAULT_CATEGORY
        by_cat[cid].append(it)
    stage_map = {st["id"]: st["short"] for st in C.VFX_PIPELINE_STAGES}
    sections = []
    for cat in C.VFX_CATEGORIES:
        group = sorted(by_cat.get(cat["id"], []), key=lambda x: -x.score)
        if not group:
            continue
        sections.append({
            "id": cat["id"], "label": cat["label"], "color": cat["color"],
            "count": len(group),
            "items": [{
                "title": i.title, "url": i.url, "sources": i.sources[:4],
                "score": i.score, "confidence": i.confidence,
                "published": i.published, "is_new": i.is_new,
                "maturity": i.maturity, "pipeline_stage": stage_map.get(i.pipeline_stage, "Pipeline"),
                "entities": i.entities[:5],
                "in_top": i.url in top_urls,
            } for i in group[:14]],
        })
    sections.sort(key=lambda s: -s["count"])
    return sections


def build_vfx_analysis(items: list[Item], by_id: dict, trends: dict, meta: dict,
                       memory: dict, dossiers_doc: dict) -> dict:
    stories = build_vfx_top_stories(by_id, meta, dossiers_doc, limit=10)
    top_urls = {u for s in stories for u in s["urls"]}
    sections = build_vfx_sections(items, top_urls)

    research = sorted([i for i in items if i.source_type == "arxiv"],
                      key=lambda x: -x.score)[:16]
    community = sorted([i for i in items if i.source_type == "hn"],
                       key=lambda x: -x.engagement)[:14]
    watchlist = sorted([i for i in items if i.watch], key=lambda x: -x.score)[:10]
    risks = sorted([i for i in items if i.risk], key=lambda x: -x.score)[:10]

    mat = trends.get("maturity_counts", {})
    total_items = max(len(items), 1)
    prod_ready_pct = round(100 * mat.get("Production Ready", 0) / total_items)

    # Hydrate 7 pipeline stages with live signals
    stage_items = trends.get("stage_items", {})
    pipeline_stages = []
    for st in C.VFX_PIPELINE_STAGES:
        copy_st = dict(st)
        live = stage_items.get(st["id"], [])
        copy_st["count"] = sum(1 for i in items if i.pipeline_stage == st["id"])
        copy_st["live_items"] = live
        pipeline_stages.append(copy_st)

    # Hydrate 12 readiness quadrant nodes with live hit counts
    radar_hits = trends.get("radar_hits", {})
    radar_nodes = []
    for cap in C.VFX_RADAR_CAPABILITIES:
        hit = radar_hits.get(cap["id"], {})
        node = dict(cap)
        node["hits"] = hit.get("count", 0)
        node["top_titles"] = hit.get("top_titles", [])
        radar_nodes.append(node)

    # Hydrate Wave 5 of Evolution Timeline with top live breakthroughs
    evolution_waves = [dict(w) for w in C.VFX_EVOLUTION_WAVES]
    if evolution_waves:
        evolution_waves[-1]["live_breakthroughs"] = [
            {"headline": s["headline"], "score": s["score"], "discipline": s["category_label"],
             "url": s["urls"][0] if s["urls"] else ""}
            for s in stories[:5]
        ]

    top_cats = trends["categories"][:3]
    summary_bits = [
        f"Studio coverage window ({meta['hours']}h rolling): {meta['raw_total']} raw signals filtered & consolidated into {len(items)} relevant 3D, VFX & Tech developments across {len(by_id)} clusters.",
        f"Readiness mix: {mat.get('Production Ready', 0)} Production-Ready updates ({prod_ready_pct}%), {mat.get('DCC Beta / Early Access', 0)} DCC Beta/Early-Access tools, and {len(research)} peer/preprint graphics & vision papers.",
    ]
    if top_cats:
        summary_bits.append("Discipline momentum leads in " +
                            ", ".join(f"{c[1]} ({c[3]})" for c in top_cats if c[3] > 0) + ".")
    if stories:
        summary_bits.append(f"Top breakthrough: \"{stories[0]['headline'][:78]}\" ({stories[0]['category_label']} · {stories[0]['maturity']}, score {stories[0]['score']}).")
    if trends["top_entities"]:
        summary_bits.append("Most active tools & platforms: " +
                            ", ".join(f"{e['entity']} ({e['count']})" for e in trends["top_entities"][:6]) + ".")

    return {
        "generated_at": meta["window_end"],
        "report_date": meta.get("report_date", meta["window_end"][:10]),
        "meta": meta,
        "stats": {
            "raw": meta["raw_total"],
            "unique": len(items),
            "clusters": len(by_id),
            "channels": meta["by_channel"],
            "sources": len({s for i in items for s in i.sources}),
            "papers": len([i for i in items if i.source_type == "arxiv"]),
            "production_ready_pct": prod_ready_pct,
            "new": trends["new_count"],
            "tracked": trends["tracked_count"],
            "watch": trends["watch_count"],
            "risk": trends["risk_count"],
            "hours": meta["hours"],
        },
        "executive_summary": summary_bits,
        "top_stories": stories,
        "sections": sections,
        "research": [{"title": i.title, "url": i.url, "summary": i.summary[:420],
                      "published": i.published, "sources": i.sources[:3], "entities": i.entities[:6],
                      "discipline": C.VFX_CATEGORY_MAP.get(i.category, C.VFX_CATEGORY_MAP[C.VFX_DEFAULT_CATEGORY])["label"]}
                     for i in research],
        "community": [{"title": i.title, "url": i.url, "engagement": i.engagement,
                       "entities": i.entities[:5], "published": i.published} for i in community],
        "trends": trends,
        "pipeline_stages": pipeline_stages,
        "radar_nodes": radar_nodes,
        "evolution_waves": evolution_waves,
        "evolution_benchmarks": C.VFX_EVOLUTION_BENCHMARKS,
        "dossiers": dossiers_doc,
        "role_insights": VFX_ROLE_INSIGHTS,
        "watchlist": [{"title": i.title, "url": i.url, "sources": i.sources[:3],
                       "score": i.score, "entities": i.entities[:5]} for i in watchlist],
        "risks": [{"title": i.title, "url": i.url, "sources": i.sources[:3],
                   "score": i.score, "entities": i.entities[:5]} for i in risks],
        "all_items": [i.to_dict() for i in sorted(items, key=lambda x: -x.score)],
    }

