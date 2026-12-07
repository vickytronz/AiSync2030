# -*- coding: utf-8 -*-
"""Report renderer: archive-ready Markdown + interactive HTML dashboard with flash cards."""
from __future__ import annotations

import html
import json
import os

from . import config as C, vfx_report

E = lambda s: html.escape(str(s or ""), quote=True)


def _t(iso: str) -> str:
    if not iso:
        return "—"
    try:
        return iso[:16].replace("T", " ") + " UTC"
    except Exception:
        return iso[:16]


def _bar(value: float, color: str = "#8b6cff", width: int = 120) -> str:
    pct = max(3, min(100, value))
    return (f'<span class="bar" style="width:{width}px">'
            f'<i style="width:{pct}%;background:{color}"></i></span>'
            f'<span class="bar-val">{value:.1f}</span>')


def _links(urls: list[str], sources: list[str]) -> str:
    out = []
    for i, u in enumerate(urls[:6]):
        label = sources[i] if i < len(sources) else f"Source {i+1}"
        out.append(f"[{label}]({u})")
    return " · ".join(out) if out else "—"


def _chips(values: list[str], limit: int = 8) -> str:
    return "".join(f'<span class="fc-chip">{E(v)}</span>' for v in values[:limit] if v)


# =============================================================== MARKDOWN
def render_markdown(a: dict) -> str:
    m, s, t = a["meta"], a["stats"], a["trends"]
    day = a.get("report_date") or a["generated_at"][:10]
    L: list[str] = []
    L.append(f"# {C.AGENT_NAME} · Global Tech & 3D, VFX & Tech Intelligence")
    L.append("")
    L.append(f"> **{day}** | Collection window {_t(m['window_start'])} → {_t(m['window_end'])} "
             f"({m['hours']}h) | Generated {_t(a['generated_at'])} | v{C.AGENT_VERSION}")
    L.append("> ")
    L.append(f"> {C.AGENT_TAGLINE}. **Facts** and **assessment** are kept in separate blocks; "
             "every conclusion traces back to the source index at the end.")
    L.append("")
    L.append("---")
    L.append("")

    # 0 Snapshot
    L.append("## 0 · At a Glance")
    L.append("")
    L.append("| Metric | Value | Metric | Value |")
    L.append("|---|---:|---|---:|")
    L.append(f"| Raw signals | {s['raw']} | Unique events after dedupe | {s['unique']} |")
    L.append(f"| Story clusters | {s['clusters']} | Independent sources | {s['sources']} |")
    L.append(f"| First sightings | {s['new']} | Continuing stories | {s['tracked']} |")
    L.append(f"| Watchlist items | {s['watch']} | Risk signals | {s['risk']} |")
    L.append(f"| Average importance | {t['avg_score']} | Peak importance | {t['max_score']} |")
    L.append("")
    ch = ", ".join(f"{k} {v}" for k, v in m["by_channel"].items())
    L.append(f"**Collection channels**: {ch}. {len(m['log'])} log lines, see Methodology.")
    L.append("")
    L.append("### Executive Summary")
    L.append("")
    for b in a["executive_summary"]:
        L.append(f"- {b}")
    L.append("")

    # Flash card index (Markdown companion to the interactive HTML deck)
    L.append("### Flash Card Index")
    L.append("")
    L.append("| # | Score | Headline | Domain | Sources |")
    L.append("|---:|---:|---|---|---:|")
    for i, st in enumerate(a["top_stories"], 1):
        title = st["headline"].replace("|", "\\|")
        L.append(f"| {i} | {st['score']} | [{title}](#s{i}) | {st['category_label']} | {st['source_count']} |")
    L.append("")
    L.append("> The HTML dashboard turns each of these into a **click-to-expand flash card** "
             "with the full brief. This Markdown keeps everything expanded for archiving and diffing.")
    L.append("")

    # 1 Top stories
    L.append("---")
    L.append("")
    L.append("## 1 · Today's Headlines: Deep Assessment")
    L.append("")
    L.append("> Ranked by authority × cross-source corroboration × entity weight × event signals "
             "× freshness × community heat × novelty × tracking depth. Multiple reports on the "
             "same event are merged; the source count reflects independent corroboration.")
    L.append("")
    for idx, st in enumerate(a["top_stories"], 1):
        L.append(f'<a id="s{idx}"></a>')
        L.append("")
        L.append(f"### 1.{idx} {st['headline']}")
        L.append("")
        L.append(f"| | | | |")
        L.append(f"|---|---|---|---|")
        L.append(f"| **Importance** | {st['score']} / 100 | **Confidence** | {st['confidence']} |")
        L.append(f"| **Domain** | {st['category_label']} | **Independent sources** | "
                 f"{st['source_count']} ({st['cluster_size']} items in cluster) |")
        status = "NEW · first sighting" if st["is_new"] else f"TRACKING · day {st['days_tracked']}"
        L.append(f"| **Status** | {status} | **First published** | {_t(st['published'])} |")
        L.append(f"| **Key entities** | {', '.join(st['entities']) or '—'} | "
                 f"**Key numbers** | {', '.join(st['numbers']) or '—'} |")
        L.append("")
        if st["signals"]:
            L.append(f"**Triggered signals**: {', '.join('`' + x + '`' for x in st['signals'])}")
            L.append("")
        L.append("**What happened · verified signals**")
        L.append("")
        if st["facts"]:
            for f in st["facts"]:
                L.append(f"- {f}")
        else:
            L.append(f"- {st['headline']} (title-level signal only; summary unavailable — check the source.)")
        L.append("")
        L.append("> Automated summaries are mostly title-level. The full fact chain, exact figures "
                 "and causal reading are in the Deep Research Briefs section.")
        L.append("")
        if st.get("related_editorial"):
            L.append("**Related deep dive**: " + "; ".join(f'"{x}"' for x in st["related_editorial"]))
            L.append("")
        L.append("**Context & continuity**")
        L.append("")
        L.append(f"> {st['context']}")
        L.append("")
        L.append("**Why it matters · assessment**")
        L.append("")
        L.append(f"> {st['why_it_matters']}")
        L.append("")
        L.append("**Implications**")
        L.append("")
        for imp in st["implications"]:
            L.append(f"- {imp}")
        L.append("")
        if st.get("score_breakdown"):
            L.append("**Score breakdown**: " + ", ".join(
                f"{k} {v}" for k, v in st["score_breakdown"].items()))
            L.append("")
        L.append("**Corroboration & sources**")
        L.append("")
        L.append(f"- Sources: {', '.join(st['sources']) or '—'}")
        L.append(f"- Links: {_links(st['urls'], st['sources'])}")
        if st["variants"]:
            L.append(f"- Other angles: {'; '.join(st['variants'][:3])}")
        L.append("")

    # 2 Deep research briefs
    ed = a.get("editorial") or {}
    if ed.get("deep_dives"):
        L.append("---")
        L.append("")
        L.append("## 2 · Deep Research Briefs")
        L.append("")
        L.append(f"> {ed.get('brief', '')}")
        L.append("")
        L.append("> Produced by live retrieval and source reading to add **background, exact figures "
                 "and causal chains** to automated collection. Facts carry citations; assessment is "
                 "written separately from facts.")
        if ed.get("caveat"):
            L.append(f"> **Caveat**: {ed['caveat']}")
        L.append("")
        for i, d in enumerate(ed["deep_dives"], 1):
            L.append(f"### 2.{i} {d.get('title', '')}")
            L.append("")
            if d.get("tag"):
                L.append(f"`{d['tag']}`  ")
            L.append("**Key facts**")
            L.append("")
            for f in d.get("facts", []):
                L.append(f"- {f}")
            L.append("")
            if d.get("context"):
                L.append("**Context & background**")
                L.append("")
                L.append(f"> {d['context']}")
                L.append("")
            if d.get("why_it_matters"):
                L.append("**Assessment**")
                L.append("")
                L.append(f"> {d['why_it_matters']}")
                L.append("")
            if d.get("implications"):
                L.append("**Implications / actions**")
                L.append("")
                for x in d["implications"]:
                    L.append(f"- {x}")
                L.append("")
            srcs = d.get("sources", [])
            if srcs:
                L.append("**Sources**: " + " · ".join(
                    f"[{x.get('name', 'Source')}]({x.get('url', '')})" for x in srcs))
                L.append("")

    sec_no = 3 if ed.get("deep_dives") else 2
    L.append("---")
    L.append("")
    L.append(f"## {sec_no} · Domain Landscape (by event volume)")
    L.append("")
    for j, sec in enumerate(a["sections"], 1):
        L.append(f"### {sec_no}.{j} {sec['label']} · {sec['count']} items")
        L.append("")
        L.append("| Score | Event | Sources | Status | Key entities |")
        L.append("|---:|---|---|---|---|")
        for it in sec["items"]:
            title = it["title"].replace("|", "\\|").replace("\n", " ")
            mark = "NEW" if it["is_new"] else "TRACKING"
            src = ", ".join(it["sources"][:2]) or "—"
            ent = ", ".join(it["entities"][:3]) or "—"
            L.append(f"| {it['score']:.1f} | [{title}]({it['url']}) | {src} | "
                     f"{mark} · {it['confidence']} | {ent} |")
        L.append("")

    L.append("---")
    L.append("")
    L.append(f"## {sec_no+1} · Research Frontier · New arXiv Submissions")
    L.append("")
    if a["research"]:
        for r in a["research"]:
            L.append(f"- **[{r['title']}]({r['url']})**  ")
            L.append(f"  {r['summary'][:260]}{'…' if len(r['summary']) > 260 else ''}")
            L.append(f"  <sub>{_t(r['published'])} | {', '.join(r['sources'][:2])} | "
                     f"Entities: {', '.join(r['entities']) or '—'}</sub>")
        L.append("")
    else:
        L.append("_No new arXiv entries in this window (possible rate limit or weekend)._")
        L.append("")

    L.append(f"## {sec_no+2} · Community Pulse · Hacker News")
    L.append("")
    if a["community"]:
        L.append("| Heat | Discussion | Key entities |")
        L.append("|---:|---|---|")
        for c in a["community"]:
            L.append(f"| {c['engagement']} | [{c['title']}]({c['url']}) | {', '.join(c['entities']) or '—'} |")
        L.append("")
        L.append("> Heat = points + 2 × comments; useful for early technical signals not yet "
                 "picked up by mainstream media.")
        L.append("")
    else:
        L.append("_No community data in this window._")
        L.append("")

    L.append("---")
    L.append("")
    L.append(f"## {sec_no+3} · Trend Signals")
    L.append("")
    L.append("**Domain heat**")
    L.append("")
    L.append("| Domain | Events | Relative strength |")
    L.append("|---|---:|---|")
    mx = max((x[2] for x in t["categories"]), default=1)
    for label, color, n in t["categories"]:
        blocks = "█" * max(1, round(18 * n / mx))
        L.append(f"| {label} | {n} | `{blocks}` |")
    L.append("")
    if t["rising_entities"]:
        L.append("**Rising entities** (today's mentions / 3-day baseline)")
        L.append("")
        L.append("| Entity | Today | Baseline/day | Lift |")
        L.append("|---|---:|---:|---:|")
        for r in t["rising_entities"]:
            L.append(f"| {r['entity']} | {r['today']} | {r['baseline']} | ×{r['lift']} |")
        L.append("")
    L.append("**Top 12 entities**: " + ", ".join(f"{e} ({n})" for e, n in t["top_entities"][:12]))
    L.append("")
    L.append(f"**Regions**: {', '.join(f'{k} {v}' for k, v in t['regions'])} | "
             f"**Channels**: {', '.join(f'{k} {v}' for k, v in t['channels'])}")
    L.append("")

    L.append(f"## {sec_no+4} · Watchlist (forward-looking / unconfirmed)")
    L.append("")
    if a["watchlist"]:
        for w in a["watchlist"]:
            L.append(f"- **{w['score']:.1f}** [{w['title']}]({w['url']}) — {', '.join(w['sources'][:2])}")
    else:
        L.append("_None._")
    L.append("")
    L.append("> Contains upcoming / reportedly / in talks / preview / planned phrasing. "
             "**Do not cite as established fact.**")
    L.append("")

    L.append(f"## {sec_no+5} · Risk Signals")
    L.append("")
    if a["risks"]:
        for r in a["risks"]:
            L.append(f"- **{r['score']:.1f}** [{r['title']}]({r['url']}) — {', '.join(r['sources'][:2])}")
    else:
        L.append("_No significant risk signals._")
    L.append("")

    L.append("---")
    L.append("")
    L.append(f"## {sec_no+6} · Full Item Index ({len(a['all_items'])} items)")
    L.append("")
    L.append("| # | Score | Event | Domain | Source | Time | Status |")
    L.append("|---:|---:|---|---|---|---|---|")
    for i, it in enumerate(a["all_items"], 1):
        title = it["title"].replace("|", "\\|").replace("\n", " ")[:110]
        label = C.CATEGORY_MAP.get(it["category"], C.CATEGORY_MAP[C.DEFAULT_CATEGORY])["label"]
        src = ", ".join(it["sources"][:1]) or "—"
        state = "NEW" if it["is_new"] else f"D{it['days_tracked']}"
        L.append(f"| {i} | {it['score']:.1f} | [{title}]({it['url']}) | {label} | {src} | "
                 f"{_t(it['published'])[:16]} | {state} |")
    L.append("")

    L.append("---")
    L.append("")
    L.append(f"## {sec_no+7} · Methodology, Sources & Limitations")
    L.append("")
    L.append("**Pipeline**: concurrent multi-source collection → time-window filter → title "
             "fingerprint dedupe → entity recognition & multi-label classification → story "
             "clustering → historical memory comparison → importance scoring → assessment "
             "generation → Markdown / HTML output → memory write-back.")
    L.append("")
    L.append("**Scoring** (0–100, soft cap to avoid ties): source authority 22, corroboration "
             "9 per source, key entities 4 each, event signals 2.2 per unit, freshness 12, "
             "community heat 9, novelty 5, continuity 3 per day, plus a second-pass bonus for "
             "the number of independent sources covering the same story cluster.")
    L.append("")
    L.append("**Sources**: " + ", ".join(s["name"] for s in C.RSS_SOURCES) +
             "; Google News aggregation (12 queries, including Chinese-language queries for "
             "coverage), Hacker News Algolia API, "
             f"arXiv API ({C.ARXIV_QUERY}). Chinese-language headlines are excluded from the "
             "report by default so the delivered document is fully English; set "
             "`INCLUDE_CJK_HEADLINES = True` in config.py to keep them verbatim.")
    L.append("")
    L.append("**Limitations (important)**")
    L.append("")
    L.append("- Collection depends on public RSS / APIs. Some sites rate-limit or change layout; "
             "failed channels are logged and the report degrades gracefully instead of aborting.")
    L.append("- Summaries come from source text and are not individually fact-checked. Title-level "
             "signals may lack body text — **open the original before citing**.")
    L.append("- 'Assessment / implications' is rule-driven analytical judgement, not a quote from "
             "any source, and is not investment advice.")
    L.append("- Historical memory accumulates from the first run; continuity judgements improve "
             "over the first 7 days.")
    L.append("- Community heat measures discussion volume, not factual accuracy.")
    L.append("")
    L.append("<details><summary>Run log (click to expand)</summary>")
    L.append("")
    L.append("```")
    for line in m["log"]:
        L.append(line)
    L.append("```")
    L.append("")
    L.append("</details>")
    L.append("")
    if a.get("vfx"):
        L.append(vfx_report.render_vfx_markdown(a["vfx"], day))
        L.append("")
    L.append("---")
    L.append(f"*{C.AGENT_NAME} v{C.AGENT_VERSION} · generated {_t(a['generated_at'])} · "
             f"memory state/history.json · raw data reports/{day}/raw_items.json*")
    L.append("")
    return "\n".join(L)


# =============================================================== HTML
_RADAR_SVG = (
    '<svg viewBox="0 0 36 36" width="24" height="24" aria-hidden="true">'
    '<circle cx="18" cy="18" r="15" fill="none" stroke="#38bdf8" stroke-width="1.4" opacity=".45"/>'
    '<circle cx="18" cy="18" r="9.5" fill="none" stroke="#2dd4bf" stroke-width="1.3" opacity=".65"/>'
    '<circle cx="18" cy="18" r="3" fill="#38bdf8"/>'
    '<path d="M18 18 L29 7" stroke="#2dd4bf" stroke-width="2" stroke-linecap="round"/>'
    '<circle cx="26.5" cy="10.5" r="2" fill="#34d399"/>'
    '</svg>'
)

_CSS = """
:root{--bg:#0b0e17;--panel:#131828;--panel2:#181f33;--line:#262f47;--txt:#e8ecf8;--muted:#93a0bf;
--acc:#8b6cff;--acc2:#4ea8ff;--green:#37c9a3;--amber:#ffb454;--red:#ff7a7a}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--txt);
font-family:-apple-system,BlinkMacSystemFont,"Segoe UI","PingFang SC","Microsoft YaHei",sans-serif;
line-height:1.7;font-size:15px}
a{color:#a9bcff;text-decoration:none}a:hover{text-decoration:underline}
.wrap{max-width:1180px;margin:0 auto;padding:0 22px 80px}
/* ---- BOT RADAR top bar & views ---- */
#radar-nav{position:sticky;top:0;z-index:100;background:rgba(11,14,22,.92);
backdrop-filter:blur(12px);border-bottom:1px solid #222b3d}
.rn-in{max-width:1180px;margin:0 auto;padding:10px 22px;display:flex;align-items:center;gap:14px;flex-wrap:wrap}
.rn-brand{display:flex;align-items:center;gap:10px;background:transparent;border:0;color:#f8fafc;
font:inherit;font-weight:800;font-size:15px;letter-spacing:.4px;cursor:pointer;padding:2px 4px}
.rn-mark{width:34px;height:34px;border-radius:10px;background:#101827;border:1px solid #26354d;
display:grid;place-items:center}
.rn-ver{font-size:11px;font-weight:700;padding:2px 8px;border-radius:20px;background:#132a36;
color:#7dd3fc;border:1px solid #244d63}
.rn-tabs{display:flex;gap:6px;background:#111622;border:1px solid #222b3d;border-radius:11px;padding:4px}
.rn-tab{background:transparent;border:0;color:#94a3b8;font:inherit;font-size:13px;font-weight:650;
padding:6px 14px;border-radius:8px;cursor:pointer;transition:.18s;white-space:nowrap}
.rn-tab:hover{color:#f1f5f9;background:#1a2234}
.rn-tab.active{background:#182438;color:#f8fafc;box-shadow:inset 0 0 0 1px #324666}
.rn-tab[data-view="vfx"].active{background:#0f2b33;color:#99f6e4;box-shadow:inset 0 0 0 1px #23616e}
#radar-live-anchor{margin-left:auto;display:flex;align-items:center;gap:8px;min-height:30px}
.rn-static-meta{font-size:12px;color:#8b9ab8;background:#111622;border:1px solid #222b3d;
border-radius:20px;padding:4px 12px}
.radar-view{display:none}.radar-view.active{display:block}
/* ---- Opening 2-section Hub ---- */
.hub-wrap{max-width:1180px;margin:0 auto;padding:44px 22px 72px}
.hub-head{display:flex;justify-content:space-between;align-items:flex-end;gap:20px;flex-wrap:wrap;margin-bottom:28px}
.hub-kicker{font-size:11.5px;text-transform:uppercase;letter-spacing:1.5px;color:#7dd3fc;font-weight:700;margin-bottom:6px}
.hub-title{margin:0;font-size:clamp(28px,3.8vw,40px);line-height:1.15;letter-spacing:-.5px;color:#f8fafc}
.hub-sub{margin:8px 0 0;color:#94a3b8;font-size:15px;max-width:660px}
.hub-grid{display:grid;grid-template-columns:1fr 1fr;gap:20px}
@media(max-width:900px){.hub-grid{grid-template-columns:1fr}}
.portal-card{display:flex;flex-direction:column;background:linear-gradient(165deg,#131927 0%,#0f1420 100%);
border:1px solid #263147;border-radius:18px;padding:26px 26px 24px;transition:transform .2s,border-color .2s,box-shadow .2s;
position:relative;overflow:hidden}
.portal-card:hover{transform:translateY(-3px);border-color:#3b4d6e;box-shadow:0 22px 50px #0007}
.portal-card.vfx{background:linear-gradient(165deg,#101923 0%,#0c121a 100%);border-color:#233745}
.portal-card.vfx:hover{border-color:#2dd4bf88}
.pc-eyebrow{font-size:11px;text-transform:uppercase;letter-spacing:1.3px;font-weight:700;color:#a5b4fc;margin-bottom:8px}
.portal-card.vfx .pc-eyebrow{color:#5eead4}
.portal-card h2{margin:0 0 10px;padding:0;border:0;font-size:25px;color:#f8fafc;letter-spacing:-.3px}
.pc-desc{margin:0 0 18px;color:#9fb0cc;font-size:14px;line-height:1.6}
.pc-stats{display:grid;grid-template-columns:repeat(4,1fr);gap:8px;margin-bottom:18px}
@media(max-width:520px){.pc-stats{grid-template-columns:repeat(2,1fr)}}
.pc-stat{background:#0b101b;border:1px solid #1f293d;border-radius:10px;padding:10px 11px}
.pc-stat b{display:block;font-size:20px;line-height:1.15;color:#fff}
.pc-stat span{font-size:11px;color:#8494b2}
.pc-lead{background:#0b101b;border:1px solid #1f293d;border-radius:11px;padding:12px 14px;margin-bottom:16px}
.pc-lead-lbl{font-size:10.5px;text-transform:uppercase;letter-spacing:1px;color:#7c8db0;font-weight:700;margin-bottom:4px}
.pc-lead-txt{font-size:13.5px;font-weight:600;color:#e2e8f0;line-height:1.45}
.pc-bars{display:flex;flex-direction:column;gap:7px;margin-bottom:20px}
.pc-bar-row{display:flex;align-items:center;gap:10px;font-size:12px;color:#b8c7e0}
.pc-bar-row span:first-child{width:175px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.pc-bar-track{flex:1;height:6px;background:#1b2436;border-radius:6px;overflow:hidden}
.pc-bar-track i{display:block;height:100%;border-radius:6px}
.pc-cta{margin-top:auto;display:inline-flex;align-items:center;justify-content:center;gap:8px;width:100%;
padding:12px 18px;border-radius:11px;border:1px solid #3c4d78;background:#1c2540;color:#eef2ff;
font:inherit;font-size:14.5px;font-weight:700;cursor:pointer;transition:.18s}
.pc-cta:hover{background:#273459;border-color:#6378b5}
.portal-card.vfx .pc-cta{background:#11333b;border-color:#266d78;color:#ccfbf1}
.portal-card.vfx .pc-cta:hover{background:#164550;border-color:#2dd4bf}
.hub-jumps{margin-top:22px;background:#111622;border:1px solid #222b3d;border-radius:14px;
padding:14px 18px;display:flex;align-items:center;gap:10px;flex-wrap:wrap}
.hub-jumps span{font-size:11.5px;text-transform:uppercase;letter-spacing:.9px;color:#7d8dab;font-weight:700;margin-right:4px}
.hub-jbtn{background:#161e2e;border:1px solid #26334a;color:#cbd5e1;border-radius:8px;padding:6px 12px;
font:inherit;font-size:12.5px;cursor:pointer;transition:.16s}
.hub-jbtn:hover{border-color:#38bdf8;color:#fff}
/* ---- Global Tech original layout ---- */
header{background:linear-gradient(135deg,#141a33 0%,#0b0e17 60%,#1a1330 100%);
border-bottom:1px solid var(--line);padding:38px 0 30px;margin-bottom:26px}
.brand{display:flex;align-items:center;gap:14px;flex-wrap:wrap}
.logo{width:46px;height:46px;border-radius:13px;background:#101827;border:1px solid #2a3958;
display:grid;place-items:center;font-weight:800;font-size:20px;color:#fff}
h1{font-size:27px;margin:0;letter-spacing:.3px}.tag{color:var(--muted);font-size:13px;margin-top:4px}
.meta{color:var(--muted);font-size:13px;margin-top:16px;display:flex;gap:20px;flex-wrap:wrap}
h2{font-size:20px;margin:38px 0 16px;padding-left:12px;border-left:4px solid var(--acc)}
h3{font-size:16px;margin:22px 0 10px;color:#dfe6ff}
.kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:12px;margin:20px 0}
.kpi{background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:16px 18px}
.kpi b{display:block;font-size:26px;line-height:1.2;color:#fff}
.kpi span{color:var(--muted);font-size:12px}
.card{background:var(--panel);border:1px solid var(--line);border-radius:14px;padding:20px 22px;margin:14px 0}
p,ul{margin:9px 0}ul{padding-left:20px}li{margin:5px 0}
.quote{border-left:3px solid var(--acc2);background:#141c33;padding:10px 14px;color:#c9d5f5;
border-radius:0 8px 8px 0;margin:10px 0;font-size:14px}
.badges{display:flex;gap:7px;flex-wrap:wrap;margin:10px 0}
.bdg{font-size:11px;padding:3px 9px;border-radius:20px;background:#222c48;color:#c4d0f0;border:1px solid #2d3a5e}
.bdg.a{background:#2a2150;color:#d5c6ff;border-color:#4b3a8a}
.bdg.g{background:#153a34;color:#8ce8cd;border-color:#246b5c}
.bdg.r{background:#3d1f24;color:#ffb2b2;border-color:#6b3038}
table{width:100%;border-collapse:collapse;font-size:13.5px;margin:12px 0}
th{text-align:left;color:var(--muted);font-weight:600;border-bottom:1px solid var(--line);padding:9px 8px;font-size:12px}
td{border-bottom:1px solid #1d2438;padding:9px 8px;vertical-align:top}
tr:hover td{background:#161d30}
.bar{display:inline-block;height:7px;background:#232c46;border-radius:6px;overflow:hidden;vertical-align:middle;margin-right:7px}
.bar i{display:block;height:100%;border-radius:6px}
.bar-val{font-variant-numeric:tabular-nums;color:#cdd7f5;font-size:12px}
.grid2{display:grid;grid-template-columns:1fr 1fr;gap:16px}
@media(max-width:800px){.grid2{grid-template-columns:1fr}}
.mini{color:var(--muted);font-size:12.5px}
.search{width:100%;padding:10px 14px;border-radius:9px;border:1px solid var(--line);
background:#0f1424;color:var(--txt);font-size:14px;margin:12px 0}
details{background:var(--panel);border:1px solid var(--line);border-radius:10px;padding:12px 16px;margin:10px 0}
summary{cursor:pointer;color:#c9d5f5}
pre{white-space:pre-wrap;word-break:break-word;font-size:12px;color:#9fb0d8;max-height:320px;overflow:auto}
footer{color:var(--muted);font-size:12px;text-align:center;margin-top:50px;border-top:1px solid var(--line);padding-top:20px}
.pill{display:inline-block;width:8px;height:8px;border-radius:50%;margin-right:6px}
/* ---- flash cards ---- */
.deck{display:grid;grid-template-columns:repeat(auto-fit,minmax(430px,1fr));gap:14px;align-items:start}
@media(max-width:760px){.deck{grid-template-columns:1fr}}
.deck-controls{display:flex;gap:10px;align-items:center;flex-wrap:wrap;margin-bottom:14px}
.deck-controls .hint{color:var(--muted);font-size:13px;flex:1;min-width:270px}
.btn{background:#222c48;border:1px solid #33406a;color:#dbe4ff;padding:7px 14px;border-radius:8px;
cursor:pointer;font-size:12.5px;font-family:inherit}
.btn:hover{background:#2d3a63}
.fc{background:var(--panel);border:1px solid var(--line);border-left:4px solid var(--fc,#8b6cff);
border-radius:14px;overflow:hidden;transition:box-shadow .25s,border-color .25s}
.fc:hover{border-color:#3a4670}
.fc.open{box-shadow:0 12px 40px #0007;border-color:#4a568a}
.fc-front{display:block;width:100%;text-align:left;background:transparent;border:0;color:inherit;
font:inherit;padding:16px 18px;cursor:pointer}
.fc-front:focus-visible{outline:2px solid var(--acc);outline-offset:-2px}
.fc-top{display:flex;align-items:center;gap:8px;flex-wrap:wrap;margin-bottom:10px}
.fc-rank{font-size:11px;color:#7f8db3;font-weight:700;letter-spacing:1px}
.fc-score{font-size:12px;font-weight:700;color:#fff;background:var(--fc,#8b6cff);padding:2px 9px;border-radius:20px}
.fc-cat{font-size:11.5px;color:#c4d0f0}
.fc-state{font-size:11px;padding:2px 8px;border-radius:20px;background:#153a34;color:#8ce8cd;
border:1px solid #246b5c;margin-left:auto}
.fc-title{font-size:15.5px;font-weight:650;line-height:1.45;color:#f2f5ff;margin-bottom:9px}
.fc-teaser{font-size:12.5px;color:var(--muted);line-height:1.65}
.fc-chip{display:inline-block;font-size:11px;padding:2px 7px;border-radius:5px;
background:#1d2742;color:#a9bbef;margin:2px 4px 2px 0}
.fc-foot{display:flex;justify-content:space-between;align-items:center;gap:10px;margin-top:12px;
padding-top:10px;border-top:1px solid #222b45;font-size:11.5px;color:var(--muted)}
.fc-cta{color:#b9a6ff;font-weight:600;white-space:nowrap}
.chev{display:inline-block;transition:transform .3s}
.fc.open .chev{transform:rotate(180deg)}
.fc-body{max-height:0;overflow:hidden;transition:max-height .45s cubic-bezier(.4,0,.2,1)}
.fc-body-inner{padding:2px 18px 20px;border-top:1px solid #222b45}
.fc-sec{margin-top:16px}
.fc-sec h4{font-size:12px;text-transform:uppercase;letter-spacing:.8px;color:#93a0bf;margin:0 0 8px}
.fc-sec ul{margin:0;padding-left:18px}
.fc-sec li{margin:5px 0;font-size:13.5px}
.sbar{display:flex;align-items:center;gap:8px;font-size:11.5px;color:var(--muted);margin:4px 0}
.sbar .sb-track{flex:1;height:6px;background:#222c48;border-radius:5px;overflow:hidden}
.sbar .sb-fill{height:100%;background:var(--fc,#8b6cff);border-radius:5px}
.sbar b{color:#dbe4ff;font-variant-numeric:tabular-nums;min-width:34px;text-align:right}
""" + vfx_report.VFX_CSS

_JS = """
(function(){
  var views = {
    home: document.getElementById('view-home'),
    global: document.getElementById('view-global'),
    vfx: document.getElementById('view-vfx')
  };
  function setView(name, pushHash){
    if(!views[name]) name = 'home';
    Object.keys(views).forEach(function(k){
      if(views[k]) views[k].classList.toggle('active', k === name);
    });
    document.querySelectorAll('.rn-tab').forEach(function(b){
      b.classList.toggle('active', b.getAttribute('data-view') === name);
    });
    if(pushHash){
      try{ history.replaceState(null, '', '#' + name); }catch(e){ location.hash = name; }
      window.scrollTo({top: 0, behavior: 'instant'});
    }
  }
  document.querySelectorAll('[data-view]').forEach(function(btn){
    btn.addEventListener('click', function(){
      setView(btn.getAttribute('data-view'), true);
    });
  });

  // Scoped Global Tech flash cards and table search
  var gRoot = views.global;
  function setOpen(card, open){
    var btn=card.querySelector('.fc-front'), body=card.querySelector('.fc-body');
    if(!btn || !body) return;
    card.classList.toggle('open',open);
    btn.setAttribute('aria-expanded',open?'true':'false');
    body.style.maxHeight=open?(body.scrollHeight+60)+'px':'0px';
  }
  if(gRoot){
    gRoot.querySelectorAll('.fc').forEach(function(card){
      var f = card.querySelector('.fc-front');
      if(f) f.addEventListener('click',function(){
        setOpen(card,!card.classList.contains('open'));
      });
    });
    var ea=document.getElementById('expandAll'),ca=document.getElementById('collapseAll');
    if(ea)ea.addEventListener('click',function(){gRoot.querySelectorAll('.fc').forEach(function(c){setOpen(c,true);});});
    if(ca)ca.addEventListener('click',function(){gRoot.querySelectorAll('.fc').forEach(function(c){setOpen(c,false);});});
    window.addEventListener('resize',function(){
      gRoot.querySelectorAll('.fc.open .fc-body').forEach(function(b){
        b.style.maxHeight=(b.scrollHeight+60)+'px';});
    });
    var q=document.getElementById('q');
    if(q)q.addEventListener('input',function(e){
      var v=e.target.value.toLowerCase();
      gRoot.querySelectorAll('#idx tbody tr').forEach(function(r){
        r.style.display=r.textContent.toLowerCase().indexOf(v)>-1?'':'none';});
    });
  }

  // Deep-link & quick-jump routing (always activate container before measuring scrollHeight)
  function routeHash(raw){
    var h = (raw || location.hash || '').replace(/^#/, '');
    if(!h || h === 'home'){ setView('home', false); return; }
    if(h === 'global'){ setView('global', false); return; }
    if(h === 'vfx'){ setView('vfx', false); return; }
    if(h.indexOf('vfx-') === 0){
      setView('vfx', false);
      setTimeout(function(){
        var el = document.getElementById(h);
        if(el){
          if(el.classList.contains('vfx-fc') && window.__vfxSetOpen) window.__vfxSetOpen(el, true);
          el.scrollIntoView({behavior:'smooth', block:'start'});
        }
      }, 40);
      return;
    }
    setView('global', false);
    setTimeout(function(){
      var el = document.getElementById(h);
      if(el){
        if(el.classList.contains('fc')) setOpen(el, true);
        el.scrollIntoView({behavior:'smooth', block:'center'});
      }
    }, 40);
  }
  document.querySelectorAll('[data-jump]').forEach(function(btn){
    btn.addEventListener('click', function(){
      var target = btn.getAttribute('data-jump');
      try{ history.replaceState(null, '', '#' + target); }catch(e){}
      routeHash(target);
    });
  });
  window.addEventListener('hashchange', function(){ routeHash(location.hash); });
  routeHash(location.hash);
})();
""" + vfx_report.VFX_JS


def _fc_head(idx, score, category, color, state, title, teaser, foot,
             extra="", body_id: str = ""):
    bid = body_id or f"fc-body-{idx}"
    return (
        f'<button class="fc-front" type="button" aria-expanded="false" '
        f'aria-controls="{E(bid)}">'
        f'<div class="fc-top"><span class="fc-rank">#{idx:02d}</span>'
        f'<span class="fc-score">{score}</span>'
        f'<span class="fc-cat"><span class="pill" style="background:{color}"></span>{E(category)}</span>'
        f'<span class="fc-state">{E(state)}</span></div>'
        f'<div class="fc-title">{E(title)}</div>'
        f'<div class="fc-teaser">{teaser}</div>'
        f'<div class="fc-foot"><span>{foot}</span>'
        f'<span class="fc-cta">Reveal full brief <span class="chev">&#9662;</span></span></div>'
        f'{extra}</button>')


def _story_body(st: dict) -> str:
    P: list[str] = []
    P.append('<div class="fc-body-inner">')
    P.append('<div class="fc-sec"><h4>What happened · verified signals</h4><ul>')
    for f in st["facts"] or [st["headline"] + " (summary unavailable — check the source)"]:
        P.append(f'<li>{E(f)}</li>')
    P.append('</ul></div>')
    P.append('<p class="mini">Automated summaries are mostly title-level; the full fact chain, '
             'exact figures and causal reading are in the Deep Research Briefs deck below.</p>')
    if st.get("related_editorial"):
        P.append('<p class="mini"><b>Related deep dive:</b> ' +
                 E("; ".join('"' + x + '"' for x in st["related_editorial"])) + '</p>')
    P.append(f'<div class="quote"><b>Context &amp; continuity:</b> {E(st["context"])}</div>')
    P.append(f'<div class="quote"><b>Why it matters · assessment:</b> {E(st["why_it_matters"])}</div>')
    P.append('<div class="fc-sec"><h4>Implications</h4><ul>')
    for imp in st["implications"]:
        P.append(f'<li>{E(imp)}</li>')
    P.append('</ul></div>')
    if st.get("score_breakdown"):
        P.append('<div class="fc-sec"><h4>Score breakdown</h4>')
        for k, v in st["score_breakdown"].items():
            P.append(f'<div class="sbar"><span style="width:150px">{E(k)}</span>'
                     f'<span class="sb-track"><span class="sb-fill" style="width:{min(100, v*2.6):.0f}%"></span></span>'
                     f'<b>{v}</b></div>')
        P.append('</div>')
    P.append('<div class="fc-sec"><h4>Corroboration &amp; sources</h4>')
    P.append(f'<p class="mini">{E(", ".join(st["sources"]) or "—")}</p>')
    links = " · ".join(f'<a href="{E(u)}" target="_blank" rel="noopener">Source {i+1}</a>'
                       for i, u in enumerate(st["urls"][:6])) or "—"
    P.append(f'<p class="mini">Links: {links}</p>')
    if st["variants"]:
        P.append('<p class="mini"><b>Other angles:</b> ' +
                 E("; ".join(st["variants"][:3])) + '</p>')
    P.append(f'<p class="mini">First published {E(_t(st["published"]))} · '
             f'{st["cluster_size"]} items in cluster · confidence {E(st["confidence"])}</p>')
    P.append('</div></div>')
    return "".join(P)


def _editorial_body(d: dict) -> str:
    P: list[str] = ['<div class="fc-body-inner">']
    P.append('<div class="fc-sec"><h4>Key facts</h4><ul>')
    for f in d.get("facts", []):
        P.append(f'<li>{E(f)}</li>')
    P.append('</ul></div>')
    if d.get("context"):
        P.append(f'<div class="quote"><b>Context:</b> {E(d["context"])}</div>')
    if d.get("why_it_matters"):
        P.append(f'<div class="quote"><b>Assessment:</b> {E(d["why_it_matters"])}</div>')
    if d.get("implications"):
        P.append('<div class="fc-sec"><h4>Implications / actions</h4><ul>')
        for x in d["implications"]:
            P.append(f'<li>{E(x)}</li>')
        P.append('</ul></div>')
    srcs = " · ".join(f'<a href="{E(x.get("url", ""))}" target="_blank" rel="noopener">'
                      f'{E(x.get("name", "Source"))}</a>' for x in d.get("sources", []))
    P.append(f'<div class="fc-sec"><h4>Sources</h4><p class="mini">{srcs or "—"}</p></div>')
    P.append('</div>')
    return "".join(P)


def _render_hub(a: dict, day: str) -> str:
    s, t = a["stats"], a["trends"]
    vfx = a.get("vfx") or {}
    vs, vt = vfx.get("stats", {}), vfx.get("trends", {})
    g_lead = a["top_stories"][0]["headline"] if a.get("top_stories") else "Live AI & Tech stories consolidated."
    v_lead = vfx["top_stories"][0]["headline"] if vfx.get("top_stories") else "Live 3D, VFX & Studio breakthroughs."

    g_cats = t.get("categories", [])[:3]
    g_mx = max((x[2] for x in g_cats), default=1) or 1
    g_bars = "".join(
        f'<div class="pc-bar-row"><span title="{E(lbl)}">{E(lbl)}</span>'
        f'<div class="pc-bar-track"><i style="width:{max(6, round(100 * n / g_mx))}%;background:{col}"></i></div>'
        f'<b>{n}</b></div>'
        for lbl, col, n in g_cats
    )

    v_cats = [c for c in vt.get("categories", []) if c[3] > 0][:3]
    v_mx = max((x[3] for x in v_cats), default=1) or 1
    v_bars = "".join(
        f'<div class="pc-bar-row"><span title="{E(lbl)}">{E(lbl)}</span>'
        f'<div class="pc-bar-track"><i style="width:{max(6, round(100 * tot / v_mx))}%;background:{col}"></i></div>'
        f'<b>{tot}</b></div>'
        for _cid, lbl, col, tot, _ch in v_cats
    )

    total_scanned = s.get("raw", 0) + vs.get("raw", 0)
    return f"""
<main id="view-home" class="radar-view active">
  <div class="hub-wrap">
    <div class="hub-head">
      <div>
        <div class="hub-kicker">BOT RADAR · v{E(C.AGENT_VERSION)} · {E(day)}</div>
        <h1 class="hub-title">Dual-Stream AI Intelligence Radar</h1>
        <p class="hub-sub">{total_scanned:,} live signals scanned across news, research papers, developer pulse, and studio CG journals. Choose your radar below.</p>
      </div>
    </div>

    <div class="hub-grid">
      <section class="portal-card global" aria-label="Global Tech briefing">
        <div class="pc-eyebrow">Worldwide AI &amp; Tech Briefing</div>
        <h2>Global Tech</h2>
        <p class="pc-desc">Frontier model releases, arXiv research, chips &amp; compute infrastructure, capital markets, policy &amp; safety, ranked with 30-day rolling memory.</p>
        <div class="pc-stats">
          <div class="pc-stat"><b>{s.get("unique", 0)}</b><span>Unique events</span></div>
          <div class="pc-stat"><b>{s.get("clusters", 0)}</b><span>Clusters</span></div>
          <div class="pc-stat"><b>{s.get("sources", 0)}</b><span>Sources</span></div>
          <div class="pc-stat"><b>{t.get("max_score", 0)}</b><span>Peak score</span></div>
        </div>
        <div class="pc-lead">
          <div class="pc-lead-lbl">Lead Global Headline</div>
          <div class="pc-lead-txt">{E(g_lead)}</div>
        </div>
        <div class="pc-bars">{g_bars}</div>
        <button type="button" class="pc-cta" data-view="global">Open Global Tech &rarr;</button>
      </section>

      <section class="portal-card vfx" aria-label="3D, VFX and Tech studio briefing">
        <div class="pc-eyebrow">For Artists · Supervisors · Technical Heads</div>
        <h2>3D, VFX &amp; Tech</h2>
        <p class="pc-desc">Neural 3D &amp; Gaussian Splatting, VFX simulation, animation &amp; digital humans, generative video &amp; world models, compositing, OpenUSD pipelines, graphs &amp; evolution.</p>
        <div class="pc-stats">
          <div class="pc-stat"><b>{vs.get("unique", 0)}</b><span>Studio updates</span></div>
          <div class="pc-stat"><b>{vs.get("clusters", 0)}</b><span>Clusters</span></div>
          <div class="pc-stat"><b>{vs.get("papers", 0)}</b><span>Graphics papers</span></div>
          <div class="pc-stat"><b>{vs.get("production_ready_pct", 0)}%</b><span>Prod-Ready</span></div>
        </div>
        <div class="pc-lead">
          <div class="pc-lead-lbl">Top Studio Breakthrough</div>
          <div class="pc-lead-txt">{E(v_lead)}</div>
        </div>
        <div class="pc-bars">{v_bars}</div>
        <button type="button" class="pc-cta" data-view="vfx">Open 3D, VFX &amp; Tech &rarr;</button>
      </section>
    </div>

    <div class="hub-jumps">
      <span>Quick Jump</span>
      <button type="button" class="hub-jbtn" data-jump="fc-1">Global Headlines</button>
      <button type="button" class="hub-jbtn" data-jump="global-trends">Global Trends</button>
      <button type="button" class="hub-jbtn" data-jump="vfx-radar">VFX Readiness &amp; Charts</button>
      <button type="button" class="hub-jbtn" data-jump="vfx-pipeline">7-Stage Pipeline Map</button>
      <button type="button" class="hub-jbtn" data-jump="vfx-evolution">Evolution (2020→2026+)</button>
      <button type="button" class="hub-jbtn" data-jump="vfx-dossiers">Studio Dossiers</button>
    </div>
  </div>
</main>"""


def render_html(a: dict) -> str:
    m, s, t = a["meta"], a["stats"], a["trends"]
    day = a.get("report_date") or a["generated_at"][:10]
    ed = a.get("editorial") or {}
    H: list[str] = []
    H.append('<!DOCTYPE html>\n<html lang="en"><head><meta charset="utf-8">\n'
             '<meta name="viewport" content="width=device-width,initial-scale=1">\n'
             f'<title>{E(C.AGENT_NAME)} v{E(C.AGENT_VERSION)} · {E(day)}</title>\n<style>{_CSS}</style></head><body>')

    # Sticky top navigation bar + live status anchor
    H.append(
        f'<nav id="radar-nav" aria-label="Primary radar navigation"><div class="rn-in">'
        f'<button type="button" class="rn-brand" data-view="home">'
        f'<span class="rn-mark">{_RADAR_SVG}</span><span>{E(C.AGENT_NAME)}</span>'
        f'<span class="rn-ver">v{E(C.AGENT_VERSION)}</span></button>'
        f'<div class="rn-tabs" role="tablist">'
        f'<button type="button" class="rn-tab active" data-view="home" role="tab">Overview</button>'
        f'<button type="button" class="rn-tab" data-view="global" role="tab">Global Tech</button>'
        f'<button type="button" class="rn-tab" data-view="vfx" role="tab">3D, VFX &amp; Tech</button>'
        f'</div>'
        f'<div id="radar-live-anchor"><span class="rn-static-meta">{E(day)} · {m["hours"]}h window</span></div>'
        f'</div></nav>'
    )

    # Opening 2-section hub
    H.append(_render_hub(a, day))

    # Global Tech view (existing content preserved intact)
    H.append('<main id="view-global" class="radar-view">')
    H.append(f'<header><div class="wrap"><div class="brand"><div class="logo">{_RADAR_SVG}</div><div>'
             f'<h1>{E(C.AGENT_NAME)} · Global Tech Intelligence</h1>'
             f'<div class="tag">{E(C.AGENT_TAGLINE)}</div></div></div>'
             f'<div class="meta"><span>Report date {E(day)}</span>'
             f'<span>Window {E(_t(m["window_start"]))} → {E(_t(m["window_end"]))}</span>'
             f'<span>v{E(C.AGENT_VERSION)}</span>'
             f'<span>{m["hours"]}h live collection</span></div></div></header>')
    H.append('<div class="wrap">')

    # KPIs
    H.append('<div class="kpis">')
    for label, val in [("Raw signals", s["raw"]), ("Unique events", s["unique"]),
                       ("Story clusters", s["clusters"]), ("Independent sources", s["sources"]),
                       ("First sightings", s["new"]), ("Continuing", s["tracked"]),
                       ("Watchlist", s["watch"]), ("Risk signals", s["risk"])]:
        H.append(f'<div class="kpi"><b>{val}</b><span>{label}</span></div>')
    H.append('</div>')

    H.append('<h2>Executive Summary</h2><div class="card">')
    for b in a["executive_summary"]:
        H.append(f'<p>· {E(b)}</p>')
    H.append(f'<p class="mini">Channels: {E(", ".join(f"{k} {v}" for k, v in m["by_channel"].items()))}'
             f' &nbsp;|&nbsp; average importance {t["avg_score"]} &nbsp;|&nbsp; peak {t["max_score"]}</p></div>')

    # ---- Flash cards: today's headlines ----
    H.append('<h2>Today\'s Headlines · Flash Cards</h2>')
    H.append('<div class="deck-controls"><span class="hint">'
             'Click any card to reveal the full brief — verified signals, context, assessment, '
             'implications, score breakdown and sources. Cards are also keyboard accessible '
             '(Tab + Enter/Space).</span>'
             '<button class="btn" id="expandAll" type="button">Expand all</button>'
             '<button class="btn" id="collapseAll" type="button">Collapse all</button></div>')
    H.append('<div class="deck">')
    for i, st in enumerate(a["top_stories"], 1):
        color = st["color"]
        state = "NEW" if st["is_new"] else f"DAY {st['days_tracked']}"
        teaser = ""
        if st["entities"]:
            teaser += '<b>Entities:</b> ' + _chips(st["entities"][:6])
        if st["numbers"]:
            teaser += '<br><b>Numbers:</b> ' + _chips(st["numbers"][:6])
        if st["signals"]:
            teaser += '<br><b>Signals:</b> ' + _chips(st["signals"][:6])
        if not teaser:
            teaser = '<span class="mini">No structured metadata extracted for this story.</span>'
        foot = (f'{st["source_count"]} independent sources · confidence {E(st["confidence"])} '
                f'· {st["cluster_size"]} merged reports')
        H.append(f'<article class="fc" id="fc-{i}" style="--fc:{color}">')
        H.append(_fc_head(i, st["score"], st["category_label"], color, state,
                          st["headline"], teaser, foot))
        H.append(f'<div class="fc-body" id="fc-body-{i}">{_story_body(st)}</div>')
        H.append('</article>')
    H.append('</div>')

    # ---- Flash cards: deep research briefs ----
    if ed.get("deep_dives"):
        H.append('<h2>Deep Research Briefs · Flash Cards</h2>')
        H.append(f'<div class="card"><p>{E(ed.get("brief", ""))}</p>')
        if ed.get("caveat"):
            H.append(f'<p class="mini"><b>Caveat:</b> {E(ed["caveat"])}</p>')
        H.append('<p class="mini">Facts carry citations; assessment is written separately. '
                 'This deck supplies the causal chain and exact figures that automated '
                 'collection cannot.</p></div>')
        H.append('<div class="deck">')
        for i, d in enumerate(ed["deep_dives"], 1):
            title = d.get("title", "")
            tag = d.get("tag", "Deep dive")
            facts = d.get("facts", [])
            teaser = E(facts[0][:210] + ("…" if facts and len(facts[0]) > 210 else "")) if facts else ""
            foot = f'{len(facts)} verified facts · {len(d.get("sources", []))} sources'
            H.append('<article class="fc" id="ed-%d" style="--fc:#4ea8ff">' % i)
            H.append(_fc_head(i, len(facts), tag, "#4ea8ff", "RESEARCH",
                              title, teaser, foot, body_id=f"fc-body-ed-{i}"))
            H.append(f'<div class="fc-body" id="fc-body-ed-{i}">{_editorial_body(d)}</div>')
            H.append('</article>')
        H.append('</div>')

    # Domain landscape
    H.append('<h2>Domain Landscape</h2>')
    for sec in a["sections"]:
        H.append(f'<details open><summary><span class="pill" style="background:{sec["color"]}"></span>'
                 f'<b>{E(sec["label"])}</b> · {sec["count"]} items</summary>')
        H.append('<table><thead><tr><th style="width:92px">Score</th><th>Event</th>'
                 '<th style="width:170px">Sources</th><th style="width:100px">Status</th></tr></thead><tbody>')
        for it in sec["items"]:
            state = "NEW" if it["is_new"] else "TRACKING"
            H.append(f'<tr><td>{_bar(it["score"], sec["color"], 62)}</td>'
                     f'<td><a href="{E(it["url"])}" target="_blank" rel="noopener">{E(it["title"])}</a>'
                     f'<div class="mini">{E(", ".join(it["entities"][:4]))}</div></td>'
                     f'<td class="mini">{E(", ".join(it["sources"][:2]) or "—")}</td>'
                     f'<td class="mini">{state} · {E(it["confidence"])}</td></tr>')
        H.append('</tbody></table></details>')

    # Research / community
    H.append('<div class="grid2">')
    H.append('<div><h2>Research Frontier · arXiv</h2><div class="card">')
    for r in a["research"][:12]:
        H.append(f'<p style="margin:0 0 12px"><a href="{E(r["url"])}" target="_blank" rel="noopener">'
                 f'<b>{E(r["title"])}</b></a>'
                 f'<div class="mini">{E(r["summary"][:190])}…</div>'
                 f'<div class="mini">{E(_t(r["published"]))} | '
                 f'{E(", ".join(r["entities"][:3]) or "—")}</div></p>')
    if not a["research"]:
        H.append('<p class="mini">No new arXiv entries in this window.</p>')
    H.append('</div></div>')
    H.append('<div><h2>Community Pulse · Hacker News</h2><div class="card">')
    for c in a["community"][:12]:
        H.append(f'<p style="margin:0 0 10px"><span class="bdg">{c["engagement"]} heat</span> '
                 f'<a href="{E(c["url"])}" target="_blank" rel="noopener">{E(c["title"])}</a></p>')
    if not a["community"]:
        H.append('<p class="mini">No community data in this window.</p>')
    H.append('</div></div></div>')

    # Trends
    H.append('<h2 id="global-trends">Trend Signals</h2><div class="grid2">')
    H.append('<div class="card"><h3>Domain heat</h3><table><tbody>')
    mx = max((x[2] for x in t["categories"]), default=1)
    for label, color, n in t["categories"]:
        H.append(f'<tr><td style="width:190px">{E(label)}</td>'
                 f'<td>{_bar(100*n/mx, color, 170)}</td>'
                 f'<td style="width:46px" class="mini">{n}</td></tr>')
    H.append('</tbody></table></div>')
    H.append('<div class="card"><h3>Rising entities</h3>')
    if t["rising_entities"]:
        H.append('<table><thead><tr><th>Entity</th><th>Today</th><th>Baseline/day</th>'
                 '<th>Lift</th></tr></thead><tbody>')
        for r in t["rising_entities"]:
            H.append(f'<tr><td>{E(r["entity"])}</td><td>{r["today"]}</td>'
                     f'<td>{r["baseline"]}</td><td>×{r["lift"]}</td></tr>')
        H.append('</tbody></table>')
    else:
        H.append('<p class="mini">Historical memory is still accumulating; this fills in '
                 'after a few daily runs.</p>')
    H.append(f'<p class="mini"><b>Top entities:</b> '
             f'{E(", ".join(f"{e} ({n})" for e, n in t["top_entities"][:12]))}</p>')
    H.append(f'<p class="mini"><b>Regions:</b> {E(", ".join(f"{k} {v}" for k, v in t["regions"]))} '
             f'&nbsp; <b>Channels:</b> {E(", ".join(f"{k} {v}" for k, v in t["channels"]))}</p></div>')
    H.append('</div>')

    # Watchlist / risks
    H.append('<div class="grid2">')
    for title, arr, cls in [("Watchlist · unconfirmed / forward-looking", a["watchlist"], "a"),
                            ("Risk Signals", a["risks"], "r")]:
        H.append(f'<div><h2>{E(title)}</h2><div class="card">')
        if arr:
            for w in arr:
                H.append(f'<p style="margin:0 0 9px"><span class="bdg {cls}">{w["score"]:.1f}</span> '
                         f'<a href="{E(w["url"])}" target="_blank" rel="noopener">{E(w["title"])}</a>'
                         f'<div class="mini">{E(", ".join(w["sources"][:2]))}</div></p>')
        else:
            H.append('<p class="mini">None.</p>')
        H.append('</div></div>')
    H.append('</div>')

    # Full index
    H.append('<h2>Full Item Index</h2>')
    H.append(f'<input class="search" id="q" placeholder="'
             f'Filter by headline / domain / source — {len(a["all_items"])} items">')
    H.append('<table id="idx"><thead><tr><th style="width:38px">#</th>'
             '<th style="width:88px">Score</th><th>Event</th>'
             '<th style="width:150px">Domain</th><th style="width:140px">Source</th>'
             '<th style="width:70px">Status</th></tr></thead><tbody>')
    for i, it in enumerate(a["all_items"], 1):
        label = C.CATEGORY_MAP.get(it["category"], C.CATEGORY_MAP[C.DEFAULT_CATEGORY])["label"]
        color = C.CATEGORY_MAP.get(it["category"], C.CATEGORY_MAP[C.DEFAULT_CATEGORY])["color"]
        state = "NEW" if it["is_new"] else f"D{it['days_tracked']}"
        H.append(f'<tr><td class="mini">{i}</td><td>{_bar(it["score"], color, 52)}</td>'
                 f'<td><a href="{E(it["url"])}" target="_blank" rel="noopener">{E(it["title"])}</a></td>'
                 f'<td class="mini">{E(label)}</td>'
                 f'<td class="mini">{E(", ".join(it["sources"][:1]) or "—")}</td>'
                 f'<td class="mini">{state}</td></tr>')
    H.append('</tbody></table>')

    # Methodology
    H.append('<h2>Methodology &amp; Limitations</h2><div class="card">')
    H.append('<p><b>Pipeline</b>: concurrent multi-source collection → time-window filter → '
             'title fingerprint dedupe → entity recognition &amp; multi-label classification → '
             'story clustering → historical memory comparison → importance scoring → assessment '
             'generation → Markdown / HTML output → memory write-back.</p>')
    H.append('<p><b>Scoring</b>: source authority 22 / corroboration 9 per source / key entities 4 '
             'each / event signals 2.2 / freshness 12 / community heat 9 / novelty 5 / continuity 3 '
             'per day, plus a second-pass bonus for independent sources covering the same cluster; '
             'soft-normalised to 0–100.</p>')
    H.append(f'<p class="mini"><b>Sources</b>: {E(", ".join(x["name"] for x in C.RSS_SOURCES))}; '
             'Google News aggregation (12 queries incl. Chinese), Hacker News Algolia API, arXiv API.</p>')
    H.append('<p class="mini"><b>Limitations</b>: public RSS/APIs may rate-limit or change layout '
             '(failed channels are logged; the report degrades gracefully); summaries come from source '
             'text and are not individually fact-checked — open the original before citing; '
             'assessment is rule-driven analytical judgement, not a source quote and not investment '
             'advice; historical memory accumulates from the first run, so continuity judgements '
             'sharpen over the first 7 days; community heat measures discussion, not accuracy. '
             'Chinese-language source headlines are excluded by default to keep this report '
             'English-only (set INCLUDE_CJK_HEADLINES = True in config.py to keep them verbatim).</p>')
    H.append('<details><summary>Run log</summary><pre>')
    for line in m["log"]:
        H.append(E(line))
    H.append('</pre></details></div>')

    H.append(f'<footer>{E(C.AGENT_NAME)} v{E(C.AGENT_VERSION)} · generated {E(_t(a["generated_at"]))} '
             f'· memory state/history.json · raw data reports/{E(day)}/raw_items.json</footer>')
    H.append('</div></main>')

    # 3D, VFX & Tech view
    H.append('<main id="view-vfx" class="radar-view">')
    if a.get("vfx"):
        H.append(vfx_report.render_vfx_view(a["vfx"], day))
        H.append(f'<div class="wrap"><footer>{E(C.AGENT_NAME)} v{E(C.AGENT_VERSION)} · 3D, VFX &amp; Tech · '
                 f'generated {E(_t(a["generated_at"]))} · raw data reports/{E(day)}/vfx_raw_items.json</footer></div>')
    else:
        H.append('<div class="wrap"><div class="card"><p>3D, VFX &amp; Tech stream data is unavailable for this run.</p></div></div>')
    H.append('</main>')

    H.append('<script>' + _JS + '</script></body></html>')
    return "\n".join(H)


def write_outputs(a: dict, outdir: str) -> dict:
    os.makedirs(outdir, exist_ok=True)
    day = a.get("report_date") or a["generated_at"][:10]
    md_path = os.path.join(outdir, f"BOT_RADAR_Daily_{day}.md")
    html_path = os.path.join(outdir, f"BOT_RADAR_Daily_{day}.html")
    raw_path = os.path.join(outdir, "raw_items.json")
    vfx_raw_path = os.path.join(outdir, "vfx_raw_items.json")
    with open(md_path, "w", encoding="utf-8") as f:
        f.write(render_markdown(a))
    with open(html_path, "w", encoding="utf-8") as f:
        f.write(render_html(a))
    public = {}
    for k, v in a.items():
        if k == "all_items":
            continue
        if k == "vfx" and isinstance(v, dict):
            public[k] = {vk: vv for vk, vv in v.items() if vk != "all_items"}
        else:
            public[k] = v
    with open(raw_path, "w", encoding="utf-8") as f:
        json.dump(a["all_items"], f, ensure_ascii=False, indent=2)
    if a.get("vfx"):
        with open(vfx_raw_path, "w", encoding="utf-8") as f:
            json.dump(a["vfx"].get("all_items", []), f, ensure_ascii=False, indent=2)
    with open(os.path.join(outdir, "analysis.json"), "w", encoding="utf-8") as f:
        json.dump(public, f, ensure_ascii=False, indent=2)
    return {"markdown": md_path, "html": html_path, "raw": raw_path, "vfx_raw": vfx_raw_path,
            "analysis": os.path.join(outdir, "analysis.json")}
