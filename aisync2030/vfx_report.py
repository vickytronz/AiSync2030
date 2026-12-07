# -*- coding: utf-8 -*-
"""3D, VFX & Tech visual analytics, inline SVG infographics, and studio report renderer."""
from __future__ import annotations

import html
import json
import math

from . import config as C

E = lambda s: html.escape(str(s or ""), quote=True)


def _t(iso: str) -> str:
    if not iso:
        return "—"
    try:
        return iso[:16].replace("T", " ") + " UTC"
    except Exception:
        return iso[:16]


def _bar(value: float, color: str = "#38bdf8", width: int = 110) -> str:
    pct = max(3, min(100, value))
    return (f'<span class="vfx-bar" style="width:{width}px">'
            f'<i style="width:{pct}%;background:{color}"></i></span>'
            f'<span class="vfx-bar-val">{value:.1f}</span>')


def _chips(values: list[str], limit: int = 6) -> str:
    return "".join(f'<span class="vfx-chip">{E(v)}</span>' for v in values[:limit] if v)


def _trunc(text: str, n: int) -> str:
    s = str(text or "")
    return s if len(s) <= n else s[: max(1, n - 1)] + "…"


# ================================================================
# INLINE SVG INFOGRAPHICS & CHARTS (ZERO EXTERNAL DEPENDENCIES)
# ================================================================
def svg_discipline_donut(categories: list[tuple]) -> str:
    total = sum(c[3] for c in categories)
    if total <= 0:
        return '<div class="vfx-empty">No discipline signals collected yet.</div>'

    cx, cy, r = 110, 110, 74
    circ = 2 * math.pi * r
    offset = 0.0
    segs = []
    legend = []
    for cid, label, color, cnt, _ch in categories:
        if cnt <= 0:
            continue
        frac = cnt / total
        dash = frac * circ
        gap = max(0.0, circ - dash)
        pct = round(100 * frac)
        segs.append(
            f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{color}" '
            f'stroke-width="26" stroke-dasharray="{dash:.2f} {gap:.2f}" '
            f'stroke-dashoffset="-{offset:.2f}" class="vfx-donut-seg" data-disc="{E(cid)}">'
            f'<title>{E(label)}: {cnt} ({pct}%)</title></circle>'
        )
        offset += dash
        legend.append(
            f'<button type="button" class="vfx-leg-row" data-disc-jump="{E(cid)}">'
            f'<span class="vfx-dot" style="background:{color}"></span>'
            f'<span class="vfx-leg-lbl">{E(label)}</span>'
            f'<b>{cnt}</b><span class="vfx-leg-pct">{pct}%</span></button>'
        )

    svg = (
        f'<svg viewBox="0 0 220 220" class="vfx-svg-donut" role="img" '
        f'aria-label="3D and VFX signal distribution by discipline">'
        f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="#1e2736" stroke-width="26"/>'
        f'<g transform="rotate(-90 {cx} {cy})">{"".join(segs)}</g>'
        f'<text x="{cx}" y="{cy - 4}" text-anchor="middle" fill="#f1f5f9" '
        f'font-size="26" font-weight="800">{total}</text>'
        f'<text x="{cx}" y="{cy + 16}" text-anchor="middle" fill="#94a3b8" '
        f'font-size="10.5" letter-spacing="1">SIGNALS</text></svg>'
    )
    return f'<div class="vfx-donut-wrap">{svg}<div class="vfx-leg">{"".join(legend)}</div></div>'


def svg_channel_stacked_bars(categories: list[tuple]) -> str:
    mx = max((c[3] for c in categories), default=1) or 1
    row_h = 34
    left_w = 215
    bar_w = 225
    top_pad = 24
    h = top_pad + len(categories) * row_h + 18
    w = left_w + bar_w + 56
    ch_colors = [("rss", "Industry RSS", "#38bdf8"),
                 ("news", "News", "#fb923c"),
                 ("arxiv", "arXiv Research", "#2dd4bf"),
                 ("hn", "Community HN", "#f59e0b")]

    rows = []
    for idx, (_cid, label, _color, total, ch) in enumerate(categories):
        y = top_pad + idx * row_h
        rows.append(
            f'<text x="{left_w - 10}" y="{y + 13}" text-anchor="end" '
            f'fill="#cbd5e1" font-size="11.5">{E(_trunc(label, 30))}</text>'
            f'<rect x="{left_w}" y="{y + 2}" width="{bar_w}" height="14" rx="4" fill="#1b2332"/>'
        )
        cur_x = float(left_w)
        for key, cname, col in ch_colors:
            v = ch.get(key, 0)
            if v <= 0:
                continue
            seg_w = (v / mx) * bar_w
            rows.append(
                f'<rect x="{cur_x:.1f}" y="{y + 2}" width="{max(2.0, seg_w):.1f}" height="14" '
                f'rx="2" fill="{col}"><title>{E(label)} · {cname}: {v}</title></rect>'
            )
            cur_x += seg_w
        rows.append(
            f'<text x="{left_w + bar_w + 10}" y="{y + 13}" fill="#e2e8f0" '
            f'font-size="11.5" font-weight="700">{total}</text>'
        )

    leg_items = "".join(
        f'<span class="vfx-ch-leg"><i style="background:{col}"></i>{lbl}</span>'
        for _k, lbl, col in ch_colors
    )
    svg = (
        f'<svg viewBox="0 0 {w} {h}" class="vfx-svg-full" role="img" '
        f'aria-label="Channel breakdown across 3D and VFX disciplines">'
        f'{"".join(rows)}</svg>'
    )
    return f'<div class="vfx-ch-bar-leg">{leg_items}</div>{svg}'


def svg_readiness_quadrant(radar_nodes: list[dict]) -> str:
    w, h = 640, 410
    pad_l, pad_r, pad_t, pad_b = 54, 34, 38, 44
    pw = w - pad_l - pad_r
    ph = h - pad_t - pad_b
    mx = pad_l + pw * 0.52
    my = pad_t + ph * 0.50

    # Background quadrants
    parts = [
        f'<rect x="{pad_l}" y="{pad_t}" width="{pw}" height="{ph}" rx="10" fill="#0e131d" stroke="#242e42"/>',
        f'<rect x="{mx:.1f}" y="{pad_t}" width="{pad_l + pw - mx:.1f}" height="{my - pad_t:.1f}" fill="#102527" opacity="0.55"/>',
        f'<line x1="{mx:.1f}" y1="{pad_t}" x2="{mx:.1f}" y2="{pad_t + ph}" stroke="#2b3850" stroke-dasharray="4 4"/>',
        f'<line x1="{pad_l}" y1="{my:.1f}" x2="{pad_l + pw}" y2="{my:.1f}" stroke="#2b3850" stroke-dasharray="4 4"/>',
        f'<text x="{pad_l + 10}" y="{pad_t + 16}" fill="#64748b" font-size="10.5" font-weight="700">WATCH &amp; R&amp;D LAB</text>',
        f'<text x="{pad_l + pw - 10}" y="{pad_t + 16}" text-anchor="end" fill="#2dd4bf" font-size="10.5" font-weight="700">ADOPT IN PRODUCTION</text>',
        f'<text x="{pad_l + 10}" y="{pad_t + ph - 10}" fill="#64748b" font-size="10.5">EARLY EXPERIMENTAL</text>',
        f'<text x="{pad_l + pw - 10}" y="{pad_t + ph - 10}" text-anchor="end" fill="#94a3b8" font-size="10.5">UTILITY / COMMODITY</text>',
        f'<text x="{pad_l + pw / 2:.1f}" y="{h - 12}" text-anchor="middle" fill="#94a3b8" font-size="11.5">Pipeline Maturity (Research Prototype → Production Standard)</text>',
        f'<text x="16" y="{pad_t + ph / 2:.1f}" text-anchor="middle" fill="#94a3b8" font-size="11.5" transform="rotate(-90 16 {pad_t + ph / 2:.1f})">Studio Impact</text>',
    ]

    vcol = {"ADOPT NOW": "#34d399", "PILOT": "#f59e0b", "WATCH": "#38bdf8"}
    label_offsets = {
        "ai_denoise": (-10, 17, "end"),
        "nuke_copycat": (-10, 16, "end"),
        "previs_gen": (0, 19, "middle"),
        "depth_flow": (-10, 17, "end"),
        "openusd_omni": (0, 18, "middle"),
        "markerless_mocap": (0, 18, "middle"),
        "gsplat_vfx": (0, 19, "middle"),
        "gen_video_shots": (0, 20, "middle"),
        "gen_3d_assets": (0, 19, "middle"),
        "neural_relight": (0, 19, "middle"),
        "world_models_4d": (10, 17, "start"),
        "neural_physics": (10, 17, "start"),
    }

    for n in radar_nodes:
        nx = pad_l + (max(5, min(97, n["x"])) / 100.0) * pw
        ny = pad_t + (1.0 - max(5, min(95, n["y"])) / 100.0) * ph
        col = vcol.get(n["verdict"], "#38bdf8")
        hits = n.get("hits", 0)
        r = 7.0 + min(6.0, hits * 0.45)
        if hits > 0:
            parts.append(
                f'<circle cx="{nx:.1f}" cy="{ny:.1f}" r="{r + 5:.1f}" fill="{col}" opacity="0.18"/>'
            )
        parts.append(
            f'<circle cx="{nx:.1f}" cy="{ny:.1f}" r="{r:.1f}" fill="{col}" stroke="#0b0e14" '
            f'stroke-width="2" class="vfx-radar-dot" data-radar-id="{E(n["id"])}" '
            f'tabindex="0" role="button" aria-label="{E(n["label"])}">'
            f'<title>{E(n["label"])} ({n["verdict"]}) · {hits} live signals</title></circle>'
        )
        dx, dy, anchor = label_offsets.get(n["id"], (0, 18, "middle"))
        lbl = n["short"] + (f" ({hits})" if hits else "")
        parts.append(
            f'<text x="{nx + dx:.1f}" y="{ny + dy:.1f}" text-anchor="{anchor}" '
            f'fill="#dbeafe" font-size="10.5" class="vfx-radar-lbl" data-radar-id="{E(n["id"])}">{E(lbl)}</text>'
        )

    svg = (
        f'<svg viewBox="0 0 {w} {h}" class="vfx-svg-full" role="img" '
        f'aria-label="Production Readiness Quadrant for 3D and VFX AI tools">{"".join(parts)}</svg>'
    )
    default_node = radar_nodes[1] if len(radar_nodes) > 1 else radar_nodes[0]
    verdict_cls = "adopt" if default_node["verdict"] == "ADOPT NOW" else ("pilot" if default_node["verdict"] == "PILOT" else "watch")
    top_links = "".join(
        f'<li><a href="{E(t["url"])}" target="_blank" rel="noopener">{E(t["title"])}</a> '
        f'<span class="vfx-mini">({t["score"]})</span></li>'
        for t in default_node.get("top_titles", [])
    ) or '<li class="vfx-mini">No exact live matches in current rolling window — reference studio benchmark active.</li>'

    inspector = (
        f'<div class="vfx-radar-insp" id="vfx-radar-insp">'
        f'<div class="vfx-insp-top"><span class="vfx-verdict {verdict_cls}" id="vfx-insp-verdict">{E(default_node["verdict"])}</span>'
        f'<span class="vfx-mini" id="vfx-insp-hits">{default_node.get("hits", 0)} live signals matched</span></div>'
        f'<h4 id="vfx-insp-title">{E(default_node["label"])}</h4>'
        f'<p id="vfx-insp-summary">{E(default_node["summary"])}</p>'
        f'<div class="vfx-insp-sub">Related live updates</div>'
        f'<ul id="vfx-insp-links">{top_links}</ul>'
        f'<p class="vfx-mini" style="margin-top:10px">Tip: Click any node on the radar to inspect studio readiness &amp; live articles.</p>'
        f'</div>'
    )
    return f'<div class="vfx-quad-grid"><div>{svg}</div>{inspector}</div>'


def svg_tool_velocity(top_entities: list[dict]) -> str:
    if not top_entities:
        return '<div class="vfx-empty">No tool mentions detected in this window.</div>'
    mx = max((e["count"] for e in top_entities), default=1) or 1
    row_h = 28
    left_w = 160
    bar_w = 240
    top_pad = 12
    h = top_pad + len(top_entities) * row_h + 14
    w = left_w + bar_w + 95
    rows = []
    for idx, ent in enumerate(top_entities):
        y = top_pad + idx * row_h
        cnt = ent["count"]
        avg = ent["avg_score"]
        lw = max(8.0, (cnt / mx) * bar_w)
        col = "#2dd4bf" if idx < 3 else ("#38bdf8" if idx < 7 else "#94a3b8")
        rows.append(
            f'<text x="{left_w - 10}" y="{y + 13}" text-anchor="end" fill="#e2e8f0" font-size="11.5">{E(_trunc(ent["entity"], 22))}</text>'
            f'<line x1="{left_w}" y1="{y + 9}" x2="{left_w + lw:.1f}" y2="{y + 9}" stroke="{col}" stroke-width="5" stroke-linecap="round"/>'
            f'<circle cx="{left_w + lw:.1f}" cy="{y + 9}" r="5" fill="{col}"/>'
            f'<text x="{left_w + lw + 10:.1f}" y="{y + 13}" fill="#f1f5f9" font-size="11" font-weight="700">{cnt} <tspan fill="#64748b" font-weight="400">· avg {avg}</tspan></text>'
        )
    return (
        f'<svg viewBox="0 0 {w} {h}" class="vfx-svg-full" role="img" '
        f'aria-label="Top 3D and VFX tools and labs by signal count">{"".join(rows)}</svg>'
    )


def svg_daily_timeline(daily_series: list[dict]) -> str:
    if not daily_series:
        return '<div class="vfx-empty">No timestamped signals available for 7-day curve.</div>'
    w, h = 540, 225
    pad_l, pad_r, pad_t, pad_b = 38, 22, 22, 34
    pw = w - pad_l - pad_r
    ph = h - pad_t - pad_b
    mx = max([1] + [d["industry"] for d in daily_series] + [d["research"] for d in daily_series])
    n = len(daily_series)
    step_x = pw / max(1, n - 1)

    pts_ind, pts_res = [], []
    grid = []
    for tick in (0, 0.5, 1.0):
        gy = pad_t + ph * (1 - tick)
        val = round(mx * tick)
        grid.append(f'<line x1="{pad_l}" y1="{gy:.1f}" x2="{pad_l + pw}" y2="{gy:.1f}" stroke="#1e2736"/>')
        grid.append(f'<text x="{pad_l - 8}" y="{gy + 4:.1f}" text-anchor="end" fill="#64748b" font-size="10">{val}</text>')

    x_labels = []
    dots = []
    for i, d in enumerate(daily_series):
        x = pad_l + i * step_x
        yi = pad_t + ph - (d["industry"] / mx) * ph
        yr = pad_t + ph - (d["research"] / mx) * ph
        pts_ind.append(f"{x:.1f},{yi:.1f}")
        pts_res.append(f"{x:.1f},{yr:.1f}")
        x_labels.append(f'<text x="{x:.1f}" y="{h - 10}" text-anchor="middle" fill="#94a3b8" font-size="10.5">{E(d["label"])}</text>')
        dots.append(f'<circle cx="{x:.1f}" cy="{yi:.1f}" r="4" fill="#38bdf8" stroke="#0b0e14" stroke-width="1.5"><title>{E(d["label"])} Industry: {d["industry"]}</title></circle>')
        dots.append(f'<circle cx="{x:.1f}" cy="{yr:.1f}" r="4" fill="#2dd4bf" stroke="#0b0e14" stroke-width="1.5"><title>{E(d["label"])} Research: {d["research"]}</title></circle>')

    area_ind = f'{pad_l:.1f},{pad_t + ph:.1f} ' + " ".join(pts_ind) + f' {pad_l + (n - 1) * step_x:.1f},{pad_t + ph:.1f}'
    svg = (
        f'<svg viewBox="0 0 {w} {h}" class="vfx-svg-full" role="img" aria-label="7-day industry vs research velocity">'
        f'{"".join(grid)}'
        f'<polygon points="{area_ind}" fill="#38bdf8" opacity="0.12"/>'
        f'<polyline points="{" ".join(pts_ind)}" fill="none" stroke="#38bdf8" stroke-width="2.5" stroke-linejoin="round"/>'
        f'<polyline points="{" ".join(pts_res)}" fill="none" stroke="#2dd4bf" stroke-width="2.5" stroke-dasharray="5 3" stroke-linejoin="round"/>'
        f'{"".join(dots)}{"".join(x_labels)}</svg>'
    )
    leg = (
        '<div class="vfx-ch-bar-leg">'
        '<span class="vfx-ch-leg"><i style="background:#38bdf8"></i>Industry &amp; DCC Press</span>'
        '<span class="vfx-ch-leg"><i style="background:#2dd4bf"></i>arXiv Graphics &amp; Vision Papers</span>'
        '</div>'
    )
    return leg + svg


def svg_pipeline_map(pipeline_stages: list[dict]) -> str:
    w, h = 1040, 148
    box_w, box_h = 128, 108
    gap = 18
    start_x, start_y = 14, 20
    vcol = {"ADOPT NOW": "#34d399", "PILOT": "#f59e0b", "WATCH": "#38bdf8"}
    nodes = []
    for idx, st in enumerate(pipeline_stages):
        x = start_x + idx * (box_w + gap)
        col = vcol.get(st["verdict"], "#38bdf8")
        cnt = st.get("count", 0)
        is_first = idx == 0
        active_cls = " active" if is_first else ""
        nodes.append(
            f'<g class="vfx-pipe-node{active_cls}" data-stage-id="{E(st["id"])}" tabindex="0" role="button" aria-label="{E(st["label"])}">'
            f'<rect x="{x}" y="{start_y}" width="{box_w}" height="{box_h}" rx="12" fill="#131924" stroke="{col if is_first else "#273247"}" stroke-width="{2 if is_first else 1.2}"/>'
            f'<text x="{x + 12}" y="{start_y + 22}" fill="#64748b" font-size="10" font-weight="700">STAGE 0{idx + 1}</text>'
            f'<text x="{x + 12}" y="{start_y + 42}" fill="#f1f5f9" font-size="12.5" font-weight="700">{E(_trunc(st["short"], 16))}</text>'
            f'<rect x="{x + 12}" y="{start_y + 54}" width="84" height="19" rx="9" fill="{col}" opacity="0.16"/>'
            f'<text x="{x + 54}" y="{start_y + 67}" text-anchor="middle" fill="{col}" font-size="9.5" font-weight="700">{E(st["verdict"])}</text>'
            f'<text x="{x + 12}" y="{start_y + 92}" fill="#94a3b8" font-size="11">{cnt} live signals</text>'
            f'</g>'
        )
        if idx < len(pipeline_stages) - 1:
            ax1 = x + box_w + 2
            ax2 = x + box_w + gap - 4
            ay = start_y + box_h / 2
            nodes.append(
                f'<path d="M{ax1} {ay} L{ax2} {ay} M{ax2 - 5} {ay - 4} L{ax2} {ay} L{ax2 - 5} {ay + 4}" '
                f'stroke="#475569" stroke-width="1.8" fill="none" stroke-linecap="round"/>'
            )

    svg = (
        f'<svg viewBox="0 0 {w} {h}" class="vfx-svg-pipe" role="img" '
        f'aria-label="7-stage VFX studio pipeline AI adoption map">{"".join(nodes)}</svg>'
    )
    first = pipeline_stages[0]
    return svg + _render_stage_drawer(first)


def _render_stage_drawer(st: dict) -> str:
    live_html = "".join(
        f'<li><a href="{E(it["url"])}" target="_blank" rel="noopener">{E(it["title"])}</a> '
        f'<span class="vfx-mini">({E(it["maturity"])} · {it["score"]})</span></li>'
        for it in st.get("live_items", [])
    ) or '<li class="vfx-mini">No stage-specific live items in this window — consult tool stack and role playbook below.</li>'
    tools = "".join(f'<span class="vfx-chip">{E(t)}</span>' for t in st.get("tools", []))
    verdict_cls = "adopt" if st["verdict"] == "ADOPT NOW" else ("pilot" if st["verdict"] == "PILOT" else "watch")
    return (
        f'<div class="vfx-stage-drawer" id="vfx-stage-drawer">'
        f'<div class="vfx-stage-head">'
        f'<div><span class="vfx-verdict {verdict_cls}" id="vfx-st-verdict">{E(st["verdict"])}</span> '
        f'<strong id="vfx-st-title" style="margin-left:8px;font-size:16px">{E(st["label"])}</strong></div>'
        f'<div id="vfx-st-tools">{tools}</div></div>'
        f'<div class="vfx-role-grid">'
        f'<div class="vfx-role-box" data-role-card="artist"><b>For Artists</b><p id="vfx-st-artist">{E(st["artist"])}</p></div>'
        f'<div class="vfx-role-box" data-role-card="supervisor"><b>For Supervisors</b><p id="vfx-st-sup">{E(st["supervisor"])}</p></div>'
        f'<div class="vfx-role-box" data-role-card="tech_head"><b>For Technical Heads</b><p id="vfx-st-tech">{E(st["tech_head"])}</p></div>'
        f'</div>'
        f'<div class="vfx-stage-foot"><div><b>Key Production Bottleneck:</b> <span id="vfx-st-bot">{E(st["bottleneck"])}</span></div>'
        f'<div style="margin-top:10px"><b>Latest Live Signals in This Stage:</b><ul id="vfx-st-live">{live_html}</ul></div></div>'
        f'</div>'
    )


def svg_evolution_benchmarks(benchmarks: list[dict]) -> str:
    w, h = 640, 260
    pad_l, pad_t, row_h, bar_w = 215, 28, 44, 280
    rows = [
        f'<text x="10" y="14" fill="#94a3b8" font-size="10.5" font-weight="700">CAPABILITY SHIFT (REFERENCE INDUSTRY BENCHMARKS · 2020 → 2026)</text>'
    ]
    for i, b in enumerate(benchmarks):
        y = pad_t + i * row_h
        col = b["color"]
        fw = max(12.0, (b["pct"] / 100.0) * bar_w)
        rows.append(
            f'<text x="{pad_l - 12}" y="{y + 15}" text-anchor="end" fill="#e2e8f0" font-size="11.5" font-weight="600">{E(b["metric"])}</text>'
            f'<text x="{pad_l - 12}" y="{y + 30}" text-anchor="end" fill="#64748b" font-size="10">{E(b["from_label"])} → {E(b["to_label"])}</text>'
            f'<rect x="{pad_l}" y="{y + 9}" width="{bar_w}" height="14" rx="7" fill="#1b2332"/>'
            f'<rect x="{pad_l}" y="{y + 9}" width="{fw:.1f}" height="14" rx="7" fill="{col}"/>'
            f'<text x="{pad_l + bar_w + 12}" y="{y + 20}" fill="{col}" font-size="11.5" font-weight="700">{E(b["delta"])}</text>'
        )
    return (
        f'<svg viewBox="0 0 {w} {h}" class="vfx-svg-full" role="img" '
        f'aria-label="Multi-year 3D and VFX AI capability benchmarks">{"".join(rows)}</svg>'
    )


# ================================================================
# FLASH CARDS & VIEW RENDERER
# ================================================================
def _vfx_fc_head(idx: int, score: str | float, badge: str, color: str, state: str,
                 title: str, teaser: str, foot: str, body_id: str) -> str:
    return (
        f'<button class="vfx-fc-front" type="button" aria-expanded="false" aria-controls="{E(body_id)}">'
        f'<div class="vfx-fc-top"><span class="vfx-fc-rank">#{idx:02d}</span>'
        f'<span class="vfx-fc-score" style="background:{color};color:#071018">{E(score)}</span>'
        f'<span class="vfx-fc-cat"><span class="vfx-dot" style="background:{color}"></span>{E(badge)}</span>'
        f'<span class="vfx-fc-state">{E(state)}</span></div>'
        f'<div class="vfx-fc-title">{E(title)}</div>'
        f'<div class="vfx-fc-teaser">{teaser}</div>'
        f'<div class="vfx-fc-foot"><span>{foot}</span>'
        f'<span class="vfx-fc-cta">Inspect technical brief <span class="vfx-chev">&#9662;</span></span></div>'
        f'</button>'
    )


def _vfx_story_body(st: dict) -> str:
    P: list[str] = ['<div class="vfx-fc-body-inner">']
    P.append('<div class="vfx-fc-sec"><h4>What changed · verified signals</h4><ul>')
    for f in st["facts"] or [st["headline"] + " (title-level signal — check original link)"]:
        P.append(f'<li>{E(f)}</li>')
    P.append('</ul></div>')
    if st.get("related_dossier"):
        P.append('<p class="vfx-mini"><b>Related Studio Dossier:</b> ' +
                 E("; ".join(st["related_dossier"])) + '</p>')
    rn = st.get("role_notes", {})
    P.append('<div class="vfx-role-grid" style="margin-top:12px">'
             f'<div class="vfx-role-box" data-role-card="artist"><b>Artist Impact</b><p>{E(rn.get("artist", ""))}</p></div>'
             f'<div class="vfx-role-box" data-role-card="supervisor"><b>Supervisor Impact</b><p>{E(rn.get("supervisor", ""))}</p></div>'
             f'<div class="vfx-role-box" data-role-card="tech_head"><b>Technical Head</b><p>{E(rn.get("tech_head", ""))}</p></div>'
             '</div>')
    P.append(f'<div class="vfx-quote"><b>Studio &amp; Pipeline Assessment:</b> {E(st["why_it_matters"])}</div>')
    P.append(f'<div class="vfx-quote"><b>Continuity:</b> {E(st["context"])}</div>')
    if st.get("score_breakdown"):
        P.append('<div class="vfx-fc-sec"><h4>Score breakdown</h4>')
        for k, v in st["score_breakdown"].items():
            P.append(f'<div class="vfx-sbar"><span style="width:155px">{E(k)}</span>'
                     f'<span class="vfx-sb-track"><span class="vfx-sb-fill" style="width:{min(100, v * 2.6):.0f}%;background:{st["color"]}"></span></span>'
                     f'<b>{v}</b></div>')
        P.append('</div>')
    links = " · ".join(f'<a href="{E(u)}" target="_blank" rel="noopener">Source {i + 1}</a>'
                       for i, u in enumerate(st["urls"][:6])) or "—"
    P.append('<div class="vfx-fc-sec"><h4>Sources &amp; metadata</h4>'
             f'<p class="vfx-mini">{E(", ".join(st["sources"]) or "—")}</p>'
             f'<p class="vfx-mini">Links: {links}</p>'
             f'<p class="vfx-mini">Published {E(_t(st["published"]))} · Stage: {E(st["pipeline_label"])} · '
             f'Maturity: {E(st["maturity"])} · Confidence: {E(st["confidence"])}</p></div></div>')
    return "".join(P)


def _vfx_dossier_body(d: dict) -> str:
    P: list[str] = ['<div class="vfx-fc-body-inner">']
    P.append('<div class="vfx-fc-sec"><h4>Core Technical Breakthroughs &amp; Facts</h4><ul>')
    for f in d.get("facts", []):
        P.append(f'<li>{E(f)}</li>')
    P.append('</ul></div>')
    if d.get("bottlenecks"):
        P.append('<div class="vfx-fc-sec"><h4>Production Bottlenecks &amp; Gotchas</h4><ul>')
        for b in d["bottlenecks"]:
            P.append(f'<li>{E(b)}</li>')
        P.append('</ul></div>')
    rp = d.get("role_playbook", {})
    if rp:
        P.append('<div class="vfx-role-grid" style="margin-top:12px">'
                 f'<div class="vfx-role-box" data-role-card="artist"><b>Artist Playbook</b><p>{E(rp.get("artist", ""))}</p></div>'
                 f'<div class="vfx-role-box" data-role-card="supervisor"><b>Supervisor Playbook</b><p>{E(rp.get("supervisor", ""))}</p></div>'
                 f'<div class="vfx-role-box" data-role-card="tech_head"><b>Technical Head Playbook</b><p>{E(rp.get("tech_head", ""))}</p></div>'
                 '</div>')
    srcs = " · ".join(f'<a href="{E(s.get("url", ""))}" target="_blank" rel="noopener">{E(s.get("name", "Ref"))}</a>'
                      for s in d.get("sources", []))
    P.append(f'<div class="vfx-fc-sec"><h4>Standards &amp; References</h4><p class="vfx-mini">{srcs or "—"}</p></div></div>')
    return "".join(P)


VFX_CSS = """
#view-vfx{--vbg:#0b0e14;--vpan:#121722;--vpan2:#171e2c;--vline:#232d40;--vtxt:#e8eef8;--vmut:#94a3b8;
--vcyan:#2dd4bf;--vsky:#38bdf8;--vamb:#f59e0b;--vgrn:#34d399;--vcor:#fb7185;--vorg:#fb923c;
background:var(--vbg);color:var(--vtxt)}
.vfx-hero{background:radial-gradient(850px 320px at 85% 0%,#0f2b36 0%,transparent 70%),
linear-gradient(135deg,#0f1520 0%,#0b0e14 70%);border-bottom:1px solid var(--vline);padding:34px 0 26px;margin-bottom:24px}
.vfx-hero h1{margin:0;font-size:26px;letter-spacing:-.3px;color:#f8fafc}
.vfx-hero .tag{color:var(--vmut);font-size:13.5px;margin-top:5px}
.vfx-hero .meta{color:var(--vmut);font-size:12.5px;margin-top:12px;display:flex;gap:18px;flex-wrap:wrap}
.vfx-toolbar{display:flex;justify-content:space-between;align-items:center;gap:14px;flex-wrap:wrap;
background:var(--vpan);border:1px solid var(--vline);border-radius:14px;padding:12px 16px;margin-bottom:18px}
.vfx-pill-grp{display:flex;gap:6px;flex-wrap:wrap;align-items:center}
.vfx-pill-lbl{font-size:11.5px;text-transform:uppercase;letter-spacing:.9px;color:var(--vmut);margin-right:6px;font-weight:700}
.vfx-rbtn,.vfx-dbtn{background:#182030;border:1px solid #28344b;color:#cbd5e1;border-radius:8px;
padding:6px 12px;font-size:12.5px;font-weight:600;cursor:pointer;font-family:inherit;transition:.18s}
.vfx-rbtn:hover,.vfx-dbtn:hover{border-color:var(--vsky);color:#fff}
.vfx-rbtn.active{background:#0f2e36;border-color:var(--vcyan);color:#99f6e4}
.vfx-dbtn.active{background:#122a40;border-color:var(--vsky);color:#bae6fd}
.vfx-role-banner{background:linear-gradient(90deg,#0f262c,#131b29);border:1px solid #1e424a;
border-left:4px solid var(--vcyan);border-radius:12px;padding:12px 16px;margin-bottom:20px;font-size:13.5px;color:#cbd5e1}
.vfx-role-banner b{color:#99f6e4}
#view-vfx h2{font-size:19.5px;margin:34px 0 14px;padding-left:12px;border-left:4px solid var(--vcyan);color:#f1f5f9}
#view-vfx h3{font-size:15.5px;margin:0 0 10px;color:#e2e8f0}
.vfx-kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));gap:12px;margin:18px 0}
.vfx-kpi{background:var(--vpan);border:1px solid var(--vline);border-radius:12px;padding:15px 17px}
.vfx-kpi b{display:block;font-size:25px;color:#fff;line-height:1.15}
.vfx-kpi span{font-size:12px;color:var(--vmut)}
.vfx-card{background:var(--vpan);border:1px solid var(--vline);border-radius:14px;padding:18px 20px;margin:12px 0}
.vfx-grid2{display:grid;grid-template-columns:1fr 1fr;gap:16px}
@media(max-width:880px){.vfx-grid2{grid-template-columns:1fr}}
.vfx-mini{color:var(--vmut);font-size:12.5px}
.vfx-empty{color:var(--vmut);font-size:13px;padding:24px;text-align:center}
.vfx-dot{display:inline-block;width:8px;height:8px;border-radius:50%;margin-right:6px;flex:0 0 auto}
.vfx-bar{display:inline-block;height:7px;background:#1e2738;border-radius:6px;overflow:hidden;vertical-align:middle;margin-right:7px}
.vfx-bar i{display:block;height:100%;border-radius:6px}
.vfx-bar-val{font-variant-numeric:tabular-nums;color:#cbd5e1;font-size:12px}
/* Charts & Infographics */
.vfx-donut-wrap{display:flex;align-items:center;gap:18px;flex-wrap:wrap}
.vfx-svg-donut{width:190px;height:190px;flex:0 0 auto}
.vfx-donut-seg{cursor:pointer;transition:opacity .2s}
.vfx-donut-seg:hover{opacity:.82}
.vfx-leg{flex:1;min-width:210px;display:flex;flex-direction:column;gap:6px}
.vfx-leg-row{display:flex;align-items:center;gap:8px;background:#161d2b;border:1px solid #222c3f;
border-radius:8px;padding:6px 10px;color:#dbeafe;font:inherit;font-size:12.5px;cursor:pointer;text-align:left}
.vfx-leg-row:hover{border-color:var(--vsky)}
.vfx-leg-lbl{flex:1}
.vfx-leg-pct{color:var(--vmut);font-size:11.5px;min-width:34px;text-align:right}
.vfx-svg-full{width:100%;height:auto;display:block}
.vfx-ch-bar-leg{display:flex;gap:14px;flex-wrap:wrap;margin-bottom:8px;font-size:11.5px;color:var(--vmut)}
.vfx-ch-leg{display:inline-flex;align-items:center;gap:6px}
.vfx-ch-leg i{width:10px;height:10px;border-radius:3px;display:inline-block}
.vfx-quad-grid{display:grid;grid-template-columns:1.35fr .85fr;gap:16px;align-items:start}
@media(max-width:920px){.vfx-quad-grid{grid-template-columns:1fr}}
.vfx-radar-dot,.vfx-radar-lbl{cursor:pointer;transition:opacity .2s}
.vfx-radar-lbl{paint-order:stroke;stroke:#0e131d;stroke-width:3.5px;stroke-linejoin:round}
.vfx-radar-dot:hover{opacity:.85}
.vfx-pipe-node:focus,.vfx-radar-dot:focus{outline:none}
.vfx-pipe-node:focus-visible rect{stroke:#2dd4bf;stroke-width:2.4}
.vfx-radar-insp{background:#0e131d;border:1px solid #253147;border-radius:12px;padding:16px}
.vfx-insp-top{display:flex;justify-content:space-between;align-items:center;gap:8px;margin-bottom:8px}
.vfx-radar-insp h4{margin:0 0 8px;font-size:15.5px;color:#f1f5f9}
.vfx-radar-insp p{margin:0 0 12px;font-size:13px;color:#cbd5e1;line-height:1.55}
.vfx-insp-sub{font-size:11px;text-transform:uppercase;letter-spacing:.8px;color:var(--vmut);font-weight:700;margin-bottom:6px}
.vfx-radar-insp ul{margin:0;padding-left:18px;font-size:12.5px}
.vfx-radar-insp li{margin:4px 0}
.vfx-verdict{font-size:10.5px;font-weight:700;padding:3px 9px;border-radius:20px;letter-spacing:.5px}
.vfx-verdict.adopt{background:#0f3329;color:#6ee7b7;border:1px solid #1e6b54}
.vfx-verdict.pilot{background:#35260c;color:#fcd34d;border:1px solid #785213}
.vfx-verdict.watch{background:#0f2a3f;color:#7dd3fc;border:1px solid #1f557e}
/* Pipeline SVG & Drawer */
.vfx-pipe-scroll{overflow-x:auto;padding-bottom:6px}
.vfx-svg-pipe{min-width:860px;width:100%;height:auto;display:block}
.vfx-pipe-node{cursor:pointer}
.vfx-pipe-node:hover rect{stroke:#38bdf8}
.vfx-stage-drawer{background:#0e131d;border:1px solid #253147;border-radius:12px;padding:16px 18px;margin-top:12px}
.vfx-stage-head{display:flex;justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap;margin-bottom:14px}
.vfx-role-grid{display:grid;grid-template-columns:repeat(3,1fr);gap:10px}
@media(max-width:820px){.vfx-role-grid{grid-template-columns:1fr}}
.vfx-role-box{background:#141b28;border:1px solid #243044;border-radius:10px;padding:11px 13px;transition:.2s}
.vfx-role-box.role-hl{border-color:var(--vcyan);background:#10252a;box-shadow:0 0 0 1px #2dd4bf44}
.vfx-role-box.role-dim{opacity:.52}
.vfx-role-box b{display:block;font-size:11.5px;text-transform:uppercase;letter-spacing:.7px;color:#7dd3fc;margin-bottom:5px}
.vfx-role-box p{margin:0;font-size:12.8px;color:#cbd5e1;line-height:1.5}
.vfx-stage-foot{margin-top:12px;padding-top:10px;border-top:1px solid #1e2738;font-size:13px;color:#cbd5e1}
.vfx-stage-foot ul{margin:6px 0 0;padding-left:18px;font-size:12.8px}
/* Evolution Timeline */
.vfx-wave-tabs{display:flex;gap:8px;flex-wrap:wrap;margin-bottom:14px}
.vfx-wtab{background:#161d2b;border:1px solid #263248;color:#cbd5e1;border-radius:10px;padding:8px 13px;
cursor:pointer;font:inherit;font-size:12.5px;text-align:left;transition:.18s}
.vfx-wtab:hover{border-color:var(--vsky)}
.vfx-wtab.active{background:#102b33;border-color:var(--vcyan);color:#fff}
.vfx-wtab span{display:block;font-size:10.5px;color:var(--vmut)}
.vfx-wave-panel{display:none;background:#0e131d;border:1px solid #243044;border-radius:12px;padding:18px}
.vfx-wave-panel.active{display:block}
/* Flash cards */
.vfx-deck{display:grid;grid-template-columns:repeat(auto-fit,minmax(430px,1fr));gap:14px;align-items:start}
@media(max-width:760px){.vfx-deck{grid-template-columns:1fr}}
.vfx-fc{background:var(--vpan);border:1px solid var(--vline);border-left:4px solid var(--fc,#38bdf8);
border-radius:14px;overflow:hidden;transition:box-shadow .25s,border-color .25s}
.vfx-fc.open{box-shadow:0 12px 36px #0008;border-color:#3a4b68}
.vfx-fc-front{display:block;width:100%;text-align:left;background:transparent;border:0;color:inherit;
font:inherit;padding:15px 17px;cursor:pointer}
.vfx-fc-top{display:flex;align-items:center;gap:8px;flex-wrap:wrap;margin-bottom:9px}
.vfx-fc-rank{font-size:11px;color:#7486a3;font-weight:700;letter-spacing:1px}
.vfx-fc-score{font-size:12px;font-weight:800;padding:2px 9px;border-radius:20px}
.vfx-fc-cat{font-size:11.5px;color:#cbd5e1}
.vfx-fc-state{font-size:11px;padding:2px 8px;border-radius:20px;background:#132a36;color:#7dd3fc;
border:1px solid #224d63;margin-left:auto}
.vfx-fc-title{font-size:15.5px;font-weight:650;line-height:1.45;color:#f8fafc;margin-bottom:8px}
.vfx-fc-teaser{font-size:12.5px;color:var(--vmut);line-height:1.6}
.vfx-chip{display:inline-block;font-size:11px;padding:2px 7px;border-radius:5px;
background:#1a2333;color:#bae6fd;margin:2px 4px 2px 0}
.vfx-fc-foot{display:flex;justify-content:space-between;align-items:center;gap:10px;margin-top:11px;
padding-top:9px;border-top:1px solid #1e2738;font-size:11.5px;color:var(--vmut)}
.vfx-fc-cta{color:var(--vcyan);font-weight:600;white-space:nowrap}
.vfx-chev{display:inline-block;transition:transform .3s}
.vfx-fc.open .vfx-chev{transform:rotate(180deg)}
.vfx-fc-body{max-height:0;overflow:hidden;transition:max-height .45s cubic-bezier(.4,0,.2,1)}
.vfx-fc-body-inner{padding:2px 17px 18px;border-top:1px solid #1e2738}
.vfx-fc-sec{margin-top:14px}
.vfx-fc-sec h4{font-size:11.5px;text-transform:uppercase;letter-spacing:.8px;color:var(--vmut);margin:0 0 7px}
.vfx-fc-sec ul{margin:0;padding-left:18px}
.vfx-fc-sec li{margin:4px 0;font-size:13.5px}
.vfx-quote{border-left:3px solid var(--vsky);background:#101929;padding:10px 13px;color:#cbd5e1;
border-radius:0 8px 8px 0;margin:10px 0;font-size:13.5px}
.vfx-sbar{display:flex;align-items:center;gap:8px;font-size:11.5px;color:var(--vmut);margin:4px 0}
.vfx-sb-track{flex:1;height:6px;background:#1e2738;border-radius:5px;overflow:hidden}
.vfx-sb-fill{height:100%;border-radius:5px}
.vfx-sbar b{color:#e2e8f0;font-variant-numeric:tabular-nums;min-width:32px;text-align:right}
.vfx-bdg{font-size:11px;padding:2px 8px;border-radius:20px;background:#1a2538;color:#cbd5e1;border:1px solid #2b3a54}
.vfx-bdg.a{background:#35260c;color:#fcd34d;border-color:#785213}
.vfx-bdg.r{background:#3c1922;color:#fda4af;border-color:#722a3b}
"""


_ROLE_MESSAGES = {
    "all": "<b>All Studio Roles:</b> Showing balanced intelligence across Lookdev/3D/Comp Artists, VFX &amp; CG Supervisors, and Pipeline Technical Heads.",
    "artist": "<b>Artist Focus:</b> Highlighting practical DCC tools, ComfyUI/CopyCat node workflows, retopology/delighting tips, and daily craft accelerators.",
    "supervisor": "<b>VFX &amp; CG Supervisor Focus:</b> Highlighting shot-quality readiness, ACEScg 32-bit fidelity checks, asset tiering rules, and temporal stability audits.",
    "tech_head": "<b>Technical Head Focus:</b> Highlighting OpenUSD/MaterialX schemas, local GPU VRAM economics, Rez/container packaging, and C2PA / TPN security.",
}


def render_vfx_view(vfx: dict, day: str) -> str:
    m, s, t = vfx["meta"], vfx["stats"], vfx["trends"]
    radar_nodes = vfx["radar_nodes"]
    pipeline_stages = vfx["pipeline_stages"]
    waves = vfx["evolution_waves"]
    benchmarks = vfx["evolution_benchmarks"]
    dossiers = vfx.get("dossiers") or {}

    H: list[str] = []
    H.append('<section class="vfx-hero"><div class="wrap">'
             '<h1>3D, VFX &amp; Tech · Studio AI Intelligence</h1>'
             '<div class="tag">Customized updates across 3D Geometry, VFX Simulation, Animation, Generative Video, Compositing &amp; Studio Pipelines — tailored for Artists, Supervisors &amp; Technical Heads.</div>'
             f'<div class="meta"><span>Report date {E(day)}</span>'
             f'<span>Rolling {s["hours"]}h studio window</span>'
             f'<span>{s["unique"]} curated updates across {s["sources"]} sources</span>'
             f'<span>{s["papers"]} graphics &amp; vision papers</span></div>'
             '</div></section>')

    H.append('<div class="wrap">')

    # Role + Discipline Switcher Bar
    H.append('<div class="vfx-toolbar">'
             '<div class="vfx-pill-grp"><span class="vfx-pill-lbl">Role Lens</span>'
             '<button type="button" class="vfx-rbtn active" data-role="all">All Roles</button>'
             '<button type="button" class="vfx-rbtn" data-role="artist">Artists</button>'
             '<button type="button" class="vfx-rbtn" data-role="supervisor">VFX &amp; CG Supervisors</button>'
             '<button type="button" class="vfx-rbtn" data-role="tech_head">Technical Heads</button></div>'
             '<div class="vfx-pill-grp"><span class="vfx-pill-lbl">Discipline</span>'
             '<button type="button" class="vfx-dbtn active" data-disc="all">All</button>')
    for cat in C.VFX_CATEGORIES:
        H.append(f'<button type="button" class="vfx-dbtn" data-disc="{E(cat["id"])}">'
                 f'<span class="vfx-dot" style="background:{cat["color"]}"></span>{E(cat["label"].split(",")[0].split("&")[0].strip())}</button>')
    H.append('</div></div>')
    H.append(f'<div class="vfx-role-banner" id="vfx-role-banner">{_ROLE_MESSAGES["all"]}</div>')

    # KPIs
    H.append('<div class="kpis vfx-kpis">')
    for lbl, val in [
        ("Studio Updates", s["unique"]),
        ("Breakthrough Clusters", s["clusters"]),
        ("Graphics / CV Papers", s["papers"]),
        ("Production-Ready %", f'{s["production_ready_pct"]}%'),
        ("Active Tools Tracked", len(t.get("top_entities", []))),
        ("Watchlist / Pipeline Risks", f'{s["watch"]} / {s["risk"]}'),
    ]:
        H.append(f'<div class="vfx-kpi"><b>{val}</b><span>{lbl}</span></div>')
    H.append('</div>')

    # Studio Executive Summary
    H.append('<h2>Studio Executive Briefing</h2><div class="vfx-card">')
    for b in vfx["executive_summary"]:
        H.append(f'<p>· {E(b)}</p>')
    H.append(f'<p class="vfx-mini">Channels: {E(", ".join(f"{k} {v}" for k, v in m["by_channel"].items()))} '
             f'&nbsp;|&nbsp; average score {t["avg_score"]} &nbsp;|&nbsp; peak {t["max_score"]}</p></div>')

    # Infographics & Visual Intelligence
    H.append('<h2 id="vfx-radar">Visual Intelligence &amp; Studio Infographics</h2>')
    H.append('<div class="vfx-grid2">'
             f'<div class="vfx-card"><h3>Signal Distribution by Discipline</h3>{svg_discipline_donut(t["categories"])}</div>'
             f'<div class="vfx-card"><h3>Industry Press vs Research Depth by Discipline</h3>{svg_channel_stacked_bars(t["categories"])}</div>'
             '</div>')

    H.append('<div class="vfx-card" style="margin-top:16px">'
             '<h3>Production Readiness Quadrant · Maturity vs Studio Impact</h3>'
             '<p class="vfx-mini" style="margin-bottom:12px">Halo rings pulse proportionally to live developments detected in the current rolling window. Click any capability dot to inspect adoption advice and matching live news.</p>'
             f'{svg_readiness_quadrant(radar_nodes)}</div>')

    H.append('<div class="vfx-grid2" style="margin-top:16px">'
             f'<div class="vfx-card"><h3>Top Tools, Engines &amp; Labs Velocity</h3>{svg_tool_velocity(t["top_entities"])}</div>'
             f'<div class="vfx-card"><h3>7-Day Signal Curve (Industry vs arXiv Research)</h3>{svg_daily_timeline(t["daily_series"])}</div>'
             '</div>')

    # Interactive 7-Stage Pipeline Map
    H.append('<h2 id="vfx-pipeline">VFX Studio Pipeline AI Adoption Map</h2>'
             '<div class="vfx-card">'
             '<p class="vfx-mini" style="margin-bottom:10px">Click any stage from Previs to DI/Delivery to inspect recommended AI tools, bottlenecks, live stage news, and guidance for Artists, Supervisors, and Technical Heads.</p>'
             f'<div class="vfx-pipe-scroll">{svg_pipeline_map(pipeline_stages)}</div></div>')

    # Evolution & Technological Breakthroughs
    H.append('<h2 id="vfx-evolution">Evolution &amp; Technological Breakthroughs (2020 → 2026+)</h2>'
             '<div class="vfx-card">')
    H.append('<div class="vfx-wave-tabs" id="vfx-wave-tabs">')
    for idx, w in enumerate(waves):
        cls = " active" if idx == len(waves) - 1 else ""
        H.append(f'<button type="button" class="vfx-wtab{cls}" data-wave-idx="{idx}">'
                 f'<b>{E(w["era"])}</b><span>{E(w["status"])}</span></button>')
    H.append('</div>')
    for idx, w in enumerate(waves):
        cls = " active" if idx == len(waves) - 1 else ""
        H.append(f'<div class="vfx-wave-panel{cls}" data-wave-panel="{idx}">'
                 f'<h3 style="margin-top:0">{E(w["era"])} — {E(w["title"])}</h3>'
                 '<ul>')
        for b in w["breakthroughs"]:
            H.append(f'<li>{E(b)}</li>')
        H.append('</ul>'
                 f'<div class="vfx-quote"><b>Pipeline Shift:</b> {E(w["pipeline_shift"])}</div>')
        if w.get("live_breakthroughs"):
            H.append('<div style="margin-top:12px"><b style="font-size:12px;color:#7dd3fc;text-transform:uppercase">Live Wave-5 Breakthroughs This Week:</b><ul>')
            for lb in w["live_breakthroughs"]:
                H.append(f'<li><span class="vfx-bdg">{lb["score"]}</span> '
                         f'<a href="{E(lb["url"])}" target="_blank" rel="noopener">{E(lb["headline"])}</a> '
                         f'<span class="vfx-mini">({E(lb["discipline"])})</span></li>')
            H.append('</ul></div>')
        H.append('</div>')
    H.append(f'<div style="margin-top:18px;padding-top:14px;border-top:1px solid #1e2738">{svg_evolution_benchmarks(benchmarks)}</div>')
    H.append('</div>')

    # Top Breakthroughs Flash Cards
    H.append('<h2 id="vfx-breakthroughs">Latest 3D, VFX &amp; Tech Breakthroughs · Flash Cards</h2>')
    H.append('<div class="deck-controls"><span class="hint">'
             'Click any card to expand verified signals, Artist/Supervisor/Tech Head impact, score breakdown and sources. Filter by Discipline or Role above.</span>'
             '<button class="btn" id="vfxExpandAll" type="button">Expand all</button>'
             '<button class="btn" id="vfxCollapseAll" type="button">Collapse all</button></div>')
    H.append('<div class="vfx-deck" id="vfx-top-deck">')
    for i, st in enumerate(vfx["top_stories"], 1):
        color = st["color"]
        state = f'{st["maturity"]} · ' + ("NEW" if st["is_new"] else f'DAY {st["days_tracked"]}')
        teaser = f'<b>Stage:</b> <span class="vfx-chip">{E(st["pipeline_label"])}</span> '
        if st["entities"]:
            teaser += '<b>Tools/Labs:</b> ' + _chips(st["entities"][:5])
        if st["numbers"]:
            teaser += '<br><b>Metrics:</b> ' + _chips(st["numbers"][:4])
        foot = f'{st["source_count"]} sources · confidence {E(st["confidence"])} · {st["cluster_size"]} merged'
        H.append(f'<article class="vfx-fc" id="vfx-fc-{i}" data-cat="{E(st["category"])}" style="--fc:{color}">')
        H.append(_vfx_fc_head(i, st["score"], st["category_label"], color, state,
                              st["headline"], teaser, foot, f"vfx-fc-body-{i}"))
        H.append(f'<div class="vfx-fc-body" id="vfx-fc-body-{i}">{_vfx_story_body(st)}</div>')
        H.append('</article>')
    H.append('</div>')

    # Technical Leadership & Studio Dossiers
    if dossiers.get("dossiers"):
        H.append('<h2 id="vfx-dossiers">Deep Technical Dossiers · Artists, Supervisors &amp; Technical Heads</h2>')
        H.append(f'<div class="vfx-card"><p>{E(dossiers.get("brief", ""))}</p></div>')
        H.append('<div class="vfx-deck" id="vfx-dossier-deck">')
        for i, d in enumerate(dossiers["dossiers"], 1):
            facts = d.get("facts", [])
            teaser = E(_trunc(facts[0], 195)) if facts else ""
            foot = f'{len(facts)} technical findings · {len(d.get("bottlenecks", []))} pipeline bottlenecks'
            H.append(f'<article class="vfx-fc" id="vfx-dos-{i}" data-cat="{E(d.get("discipline", "pipeline_dcc"))}" style="--fc:#2dd4bf">')
            H.append(_vfx_fc_head(i, d.get("maturity", "GUIDE").split()[0].upper(), d.get("tag", "Dossier"),
                                  "#2dd4bf", d.get("maturity", "Studio Guide"),
                                  d.get("title", ""), teaser, foot, f"vfx-dos-body-{i}"))
            H.append(f'<div class="vfx-fc-body" id="vfx-dos-body-{i}">{_vfx_dossier_body(d)}</div>')
            H.append('</article>')
        H.append('</div>')

    # Discipline Landscape
    H.append('<h2>Discipline Landscape</h2>')
    for sec in vfx["sections"]:
        H.append(f'<details open><summary><span class="vfx-dot" style="background:{sec["color"]}"></span>'
                 f'<b>{E(sec["label"])}</b> · {sec["count"]} items</summary>')
        H.append('<table><thead><tr><th style="width:92px">Score</th><th>Update</th>'
                 '<th style="width:140px">Stage / Maturity</th><th style="width:155px">Sources</th></tr></thead><tbody>')
        for it in sec["items"]:
            H.append(f'<tr><td>{_bar(it["score"], sec["color"], 58)}</td>'
                     f'<td><a href="{E(it["url"])}" target="_blank" rel="noopener">{E(it["title"])}</a>'
                     f'<div class="vfx-mini">{E(", ".join(it["entities"][:4]))}</div></td>'
                     f'<td class="vfx-mini">{E(it["pipeline_stage"])}<br>{E(it["maturity"])}</td>'
                     f'<td class="vfx-mini">{E(", ".join(it["sources"][:2]) or "—")}</td></tr>')
        H.append('</tbody></table></details>')

    # Research Frontier + Community Pulse
    H.append('<div class="vfx-grid2">'
             '<div><h2>Graphics &amp; Vision Research · arXiv cs.GR / cs.CV</h2><div class="vfx-card">')
    for r in vfx["research"][:12]:
        H.append(f'<p style="margin:0 0 12px"><span class="vfx-bdg">{E(r["discipline"])}</span> '
                 f'<a href="{E(r["url"])}" target="_blank" rel="noopener"><b>{E(r["title"])}</b></a>'
                 f'<div class="vfx-mini">{E(_trunc(r["summary"], 185))}</div>'
                 f'<div class="vfx-mini">{E(_t(r["published"]))} | {E(", ".join(r["sources"][:2]))}</div></p>')
    if not vfx["research"]:
        H.append('<p class="vfx-mini">No new cs.GR/cs.CV entries in this window.</p>')
    H.append('</div></div>'
             '<div><h2>Community &amp; Toolmakers Pulse · Hacker News</h2><div class="vfx-card">')
    for c in vfx["community"][:12]:
        H.append(f'<p style="margin:0 0 10px"><span class="vfx-bdg">{c["engagement"]} heat</span> '
                 f'<a href="{E(c["url"])}" target="_blank" rel="noopener">{E(c["title"])}</a></p>')
    if not vfx["community"]:
        H.append('<p class="vfx-mini">No community toolmaker signals in this window.</p>')
    H.append('</div></div></div>')

    # Watchlist & Pipeline Risks
    H.append('<div class="vfx-grid2">')
    for title, arr, cls in [("Studio Watchlist · Beta / Upcoming", vfx["watchlist"], "a"),
                            ("Pipeline, Legal &amp; IP Risk Signals", vfx["risks"], "r")]:
        H.append(f'<div><h2>{title}</h2><div class="vfx-card">')
        if arr:
            for w in arr:
                H.append(f'<p style="margin:0 0 9px"><span class="vfx-bdg {cls}">{w["score"]:.1f}</span> '
                         f'<a href="{E(w["url"])}" target="_blank" rel="noopener">{E(w["title"])}</a>'
                         f'<div class="vfx-mini">{E(", ".join(w["sources"][:2]))}</div></p>')
        else:
            H.append('<p class="vfx-mini">None detected in current window.</p>')
        H.append('</div></div>')
    H.append('</div>')

    # Full Searchable Index
    H.append('<h2>Full 3D, VFX &amp; Tech Index</h2>')
    H.append(f'<input class="search" id="vfx-q" placeholder="'
             f'Filter by headline, DCC, pipeline stage, or maturity — {len(vfx["all_items"])} items">')
    H.append('<table id="vfx-idx"><thead><tr><th style="width:36px">#</th>'
             '<th style="width:86px">Score</th><th>Update</th>'
             '<th style="width:165px">Discipline</th><th style="width:130px">Maturity</th>'
             '<th style="width:130px">Source</th></tr></thead><tbody>')
    for i, it in enumerate(vfx["all_items"], 1):
        cat_obj = C.VFX_CATEGORY_MAP.get(it["category"], C.VFX_CATEGORY_MAP[C.VFX_DEFAULT_CATEGORY])
        H.append(f'<tr><td class="vfx-mini">{i}</td><td>{_bar(it["score"], cat_obj["color"], 50)}</td>'
                 f'<td><a href="{E(it["url"])}" target="_blank" rel="noopener">{E(it["title"])}</a></td>'
                 f'<td class="vfx-mini">{E(cat_obj["label"])}</td>'
                 f'<td class="vfx-mini">{E(it.get("maturity", "—"))}</td>'
                 f'<td class="vfx-mini">{E(", ".join(it["sources"][:1]) or "—")}</td></tr>')
    H.append('</tbody></table>')

    # Methodology
    H.append('<h2>3D, VFX &amp; Tech Sources &amp; Methodology</h2><div class="vfx-card">'
             f'<p class="vfx-mini"><b>Industry &amp; Studio Feeds ({len(C.VFX_RSS_SOURCES)})</b>: '
             f'{E(", ".join(x["name"] for x in C.VFX_RSS_SOURCES))}; 8 specialized Google News queries; '
             '10 Hacker News queries; arXiv cs.GR + Computer Vision graphics/video/3D query; '
             'plus automatic frontier-lab crossovers from Global Tech.</p>'
             '<p class="vfx-mini"><b>Benchmark Note</b>: Multi-year Evolution Benchmarks (2020 → 2026+) are curated studio reference baselines illustrating hardware/algorithmic leaps alongside live rolling-window signals.</p>'
             '</div></div>')

    # Embedded client JSON for interactive Radar & Pipeline Stage inspectors
    radar_json = json.dumps({n["id"]: n for n in radar_nodes}, ensure_ascii=False).replace("</", "<\\/")
    stages_json = json.dumps({st["id"]: st for st in pipeline_stages}, ensure_ascii=False).replace("</", "<\\/")
    roles_json = json.dumps(_ROLE_MESSAGES, ensure_ascii=False).replace("</", "<\\/")
    H.append(f'<script type="application/json" id="vfx-radar-data">{radar_json}</script>')
    H.append(f'<script type="application/json" id="vfx-stage-data">{stages_json}</script>')
    H.append(f'<script type="application/json" id="vfx-role-data">{roles_json}</script>')

    return "\n".join(H)


VFX_JS = """
(function(){
  var root = document.getElementById('view-vfx');
  if(!root) return;

  function setVfxOpen(card, open){
    var btn = card.querySelector('.vfx-fc-front'), body = card.querySelector('.vfx-fc-body');
    if(!btn || !body) return;
    card.classList.toggle('open', open);
    btn.setAttribute('aria-expanded', open ? 'true' : 'false');
    body.style.maxHeight = open ? (body.scrollHeight + 80) + 'px' : '0px';
  }
  window.__vfxSetOpen = setVfxOpen;

  root.querySelectorAll('.vfx-fc').forEach(function(card){
    var btn = card.querySelector('.vfx-fc-front');
    if(btn) btn.addEventListener('click', function(){
      setVfxOpen(card, !card.classList.contains('open'));
    });
  });

  var ea = document.getElementById('vfxExpandAll'), ca = document.getElementById('vfxCollapseAll');
  if(ea) ea.addEventListener('click', function(){
    root.querySelectorAll('#vfx-top-deck .vfx-fc').forEach(function(c){
      if(c.style.display !== 'none') setVfxOpen(c, true);
    });
  });
  if(ca) ca.addEventListener('click', function(){
    root.querySelectorAll('#vfx-top-deck .vfx-fc').forEach(function(c){ setVfxOpen(c, false); });
  });

  // Search filter
  var vq = document.getElementById('vfx-q');
  if(vq) vq.addEventListener('input', function(e){
    var v = e.target.value.toLowerCase();
    root.querySelectorAll('#vfx-idx tbody tr').forEach(function(r){
      r.style.display = r.textContent.toLowerCase().indexOf(v) > -1 ? '' : 'none';
    });
  });

  // Role focus switcher
  var roleData = {};
  try{ roleData = JSON.parse(document.getElementById('vfx-role-data').textContent); }catch(e){}
  function applyRole(role){
    root.querySelectorAll('.vfx-rbtn').forEach(function(b){
      b.classList.toggle('active', b.getAttribute('data-role') === role);
    });
    var banner = document.getElementById('vfx-role-banner');
    if(banner && roleData[role]) banner.innerHTML = roleData[role];
    root.querySelectorAll('.vfx-role-box').forEach(function(box){
      var br = box.getAttribute('data-role-card');
      box.classList.toggle('role-hl', role !== 'all' && br === role);
      box.classList.toggle('role-dim', role !== 'all' && br !== role);
    });
    root.querySelectorAll('.vfx-fc.open .vfx-fc-body').forEach(function(b){
      b.style.maxHeight = (b.scrollHeight + 80) + 'px';
    });
  }
  root.querySelectorAll('.vfx-rbtn').forEach(function(b){
    b.addEventListener('click', function(){ applyRole(b.getAttribute('data-role')); });
  });

  // Discipline filter
  function applyDisc(disc){
    root.querySelectorAll('.vfx-dbtn').forEach(function(b){
      b.classList.toggle('active', b.getAttribute('data-disc') === disc);
    });
    root.querySelectorAll('#vfx-top-deck .vfx-fc').forEach(function(c){
      c.style.display = (disc === 'all' || c.getAttribute('data-cat') === disc) ? '' : 'none';
    });
  }
  root.querySelectorAll('.vfx-dbtn').forEach(function(b){
    b.addEventListener('click', function(){ applyDisc(b.getAttribute('data-disc')); });
  });
  root.querySelectorAll('[data-disc-jump]').forEach(function(b){
    b.addEventListener('click', function(){
      var d = b.getAttribute('data-disc-jump');
      applyDisc(d);
      var deck = document.getElementById('vfx-top-deck');
      if(deck) deck.scrollIntoView({behavior:'smooth', block:'start'});
    });
  });

  // Readiness Quadrant inspector
  var radarData = {};
  try{ radarData = JSON.parse(document.getElementById('vfx-radar-data').textContent); }catch(e){}
  function showRadarNode(id){
    var n = radarData[id];
    if(!n) return;
    var vd = document.getElementById('vfx-insp-verdict'),
        ht = document.getElementById('vfx-insp-hits'),
        ti = document.getElementById('vfx-insp-title'),
        sm = document.getElementById('vfx-insp-summary'),
        ul = document.getElementById('vfx-insp-links');
    if(vd){
      vd.textContent = n.verdict;
      vd.className = 'vfx-verdict ' + (n.verdict === 'ADOPT NOW' ? 'adopt' : (n.verdict === 'PILOT' ? 'pilot' : 'watch'));
    }
    if(ht) ht.textContent = (n.hits || 0) + ' live signals matched';
    if(ti) ti.textContent = n.label;
    if(sm) sm.textContent = n.summary;
    if(ul){
      ul.innerHTML = '';
      var arr = n.top_titles || [];
      if(!arr.length){
        var li = document.createElement('li');
        li.className = 'vfx-mini';
        li.textContent = 'No exact live matches in current rolling window — reference studio benchmark active.';
        ul.appendChild(li);
      } else {
        arr.forEach(function(t){
          var li = document.createElement('li');
          var a = document.createElement('a');
          a.href = t.url; a.target = '_blank'; a.rel = 'noopener'; a.textContent = t.title;
          var sp = document.createElement('span');
          sp.className = 'vfx-mini'; sp.textContent = ' (' + t.score + ')';
          li.appendChild(a); li.appendChild(sp); ul.appendChild(li);
        });
      }
    }
  }
  root.querySelectorAll('[data-radar-id]').forEach(function(el){
    el.addEventListener('click', function(){ showRadarNode(el.getAttribute('data-radar-id')); });
    el.addEventListener('keydown', function(e){
      if(e.key === 'Enter' || e.key === ' '){ e.preventDefault(); showRadarNode(el.getAttribute('data-radar-id')); }
    });
  });

  // Pipeline stage drawer
  var stageData = {};
  try{ stageData = JSON.parse(document.getElementById('vfx-stage-data').textContent); }catch(e){}
  function showStage(id){
    var st = stageData[id];
    if(!st) return;
    var vcol = {'ADOPT NOW':'#34d399','PILOT':'#f59e0b','WATCH':'#38bdf8'};
    root.querySelectorAll('.vfx-pipe-node').forEach(function(g){
      var gid = g.getAttribute('data-stage-id');
      var rect = g.querySelector('rect');
      if(rect){
        var active = gid === id;
        rect.setAttribute('stroke', active ? (vcol[st.verdict] || '#38bdf8') : '#273247');
        rect.setAttribute('stroke-width', active ? '2' : '1.2');
      }
    });
    var vd = document.getElementById('vfx-st-verdict'),
        ti = document.getElementById('vfx-st-title'),
        tl = document.getElementById('vfx-st-tools'),
        ar = document.getElementById('vfx-st-artist'),
        su = document.getElementById('vfx-st-sup'),
        te = document.getElementById('vfx-st-tech'),
        bo = document.getElementById('vfx-st-bot'),
        liWrap = document.getElementById('vfx-st-live');
    if(vd){
      vd.textContent = st.verdict;
      vd.className = 'vfx-verdict ' + (st.verdict === 'ADOPT NOW' ? 'adopt' : (st.verdict === 'PILOT' ? 'pilot' : 'watch'));
    }
    if(ti) ti.textContent = st.label;
    if(tl){
      tl.innerHTML = '';
      (st.tools || []).forEach(function(t){
        var sp = document.createElement('span'); sp.className = 'vfx-chip'; sp.textContent = t; tl.appendChild(sp);
      });
    }
    if(ar) ar.textContent = st.artist;
    if(su) su.textContent = st.supervisor;
    if(te) te.textContent = st.tech_head;
    if(bo) bo.textContent = st.bottleneck;
    if(liWrap){
      liWrap.innerHTML = '';
      var live = st.live_items || [];
      if(!live.length){
        var li = document.createElement('li'); li.className = 'vfx-mini';
        li.textContent = 'No stage-specific live items in this window — consult tool stack and role playbook above.';
        liWrap.appendChild(li);
      } else {
        live.forEach(function(item){
          var li = document.createElement('li');
          var a = document.createElement('a');
          a.href = item.url; a.target = '_blank'; a.rel = 'noopener'; a.textContent = item.title;
          var sp = document.createElement('span');
          sp.className = 'vfx-mini'; sp.textContent = ' (' + item.maturity + ' · ' + item.score + ')';
          li.appendChild(a); li.appendChild(sp); liWrap.appendChild(li);
        });
      }
    }
  }
  root.querySelectorAll('.vfx-pipe-node').forEach(function(g){
    g.addEventListener('click', function(){ showStage(g.getAttribute('data-stage-id')); });
    g.addEventListener('keydown', function(e){
      if(e.key === 'Enter' || e.key === ' '){ e.preventDefault(); showStage(g.getAttribute('data-stage-id')); }
    });
  });

  // Evolution wave tabs
  root.querySelectorAll('.vfx-wtab').forEach(function(tab){
    tab.addEventListener('click', function(){
      var idx = tab.getAttribute('data-wave-idx');
      root.querySelectorAll('.vfx-wtab').forEach(function(t){
        t.classList.toggle('active', t.getAttribute('data-wave-idx') === idx);
      });
      root.querySelectorAll('.vfx-wave-panel').forEach(function(p){
        p.classList.toggle('active', p.getAttribute('data-wave-panel') === idx);
      });
    });
  });

  window.addEventListener('resize', function(){
    root.querySelectorAll('.vfx-fc.open .vfx-fc-body').forEach(function(b){
      b.style.maxHeight = (b.scrollHeight + 80) + 'px';
    });
  });
})();
"""


def render_vfx_markdown(vfx: dict, day: str) -> str:
    m, s, t = vfx["meta"], vfx["stats"], vfx["trends"]
    L: list[str] = []
    L.append("---")
    L.append("")
    L.append(f"# {C.AGENT_NAME} · 3D, VFX & Tech Studio Intelligence ({day})")
    L.append("")
    L.append(f"> Rolling {s['hours']}h studio window | {s['unique']} curated updates across "
             f"{s['sources']} sources | {s['papers']} graphics & vision papers | "
             f"{s['production_ready_pct']}% Production-Ready")
    L.append("")
    L.append("## Studio Executive Summary")
    L.append("")
    for b in vfx["executive_summary"]:
        L.append(f"- {b}")
    L.append("")
    L.append("## Discipline Momentum")
    L.append("")
    L.append("| Discipline | Total | Industry RSS | News | arXiv | HN |")
    L.append("|---|---:|---:|---:|---:|---:|")
    for _cid, label, _col, tot, ch in t["categories"]:
        L.append(f"| {label} | {tot} | {ch.get('rss', 0)} | {ch.get('news', 0)} | "
                 f"{ch.get('arxiv', 0)} | {ch.get('hn', 0)} |")
    L.append("")
    L.append("## Latest 3D, VFX & Tech Breakthroughs")
    L.append("")
    for idx, st in enumerate(vfx["top_stories"], 1):
        L.append(f"### {idx}. {st['headline']}")
        L.append(f"- **Score**: {st['score']} | **Discipline**: {st['category_label']} | "
                 f"**Stage**: {st['pipeline_label']} | **Maturity**: {st['maturity']}")
        for f in st["facts"]:
            L.append(f"- {f}")
        rn = st.get("role_notes", {})
        L.append(f"- **Artists**: {rn.get('artist', '')}")
        L.append(f"- **Supervisors**: {rn.get('supervisor', '')}")
        L.append(f"- **Technical Heads**: {rn.get('tech_head', '')}")
        if st["urls"]:
            L.append(f"- **Sources**: {', '.join(st['sources'][:4])} ({st['urls'][0]})")
        L.append("")
    L.append("## VFX Studio Pipeline AI Adoption Map")
    L.append("")
    L.append("| Stage | Verdict | Live Signals | Key Tools | Primary Bottleneck |")
    L.append("|---|---|---:|---|---|")
    for st in vfx["pipeline_stages"]:
        L.append(f"| {st['label']} | **{st['verdict']}** | {st.get('count', 0)} | "
                 f"{', '.join(st['tools'][:3])} | {st['bottleneck']} |")
    L.append("")
    L.append("## Evolution & Technological Breakthroughs (2020 → 2026+)")
    L.append("")
    for w in vfx["evolution_waves"]:
        L.append(f"### {w['era']} — {w['title']} ({w['status']})")
        for b in w["breakthroughs"]:
            L.append(f"- {b}")
        L.append(f"> **Pipeline Shift**: {w['pipeline_shift']}")
        L.append("")
    dossiers = (vfx.get("dossiers") or {}).get("dossiers", [])
    if dossiers:
        L.append("## Deep Technical Dossiers")
        L.append("")
        for d in dossiers:
            L.append(f"### {d.get('title', '')} ({d.get('maturity', '')})")
            for f in d.get("facts", []):
                L.append(f"- {f}")
            rp = d.get("role_playbook", {})
            if rp:
                L.append(f"- **Artist Playbook**: {rp.get('artist', '')}")
                L.append(f"- **Supervisor Playbook**: {rp.get('supervisor', '')}")
                L.append(f"- **Technical Head Playbook**: {rp.get('tech_head', '')}")
            L.append("")
    return "\n".join(L)
