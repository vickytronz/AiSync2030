# -*- coding: utf-8 -*-
"""BOT RADAR orchestrator: dual Global Tech + 3D, VFX & Tech intelligence pipelines."""
from __future__ import annotations

import json
import os
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime

from . import analyst, config as C, context, report
from .collectors import collect_all, collect_vfx_all
from .model import Item, utcnow

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STATE_DIR = os.path.join(BASE_DIR, "state")
REPORT_DIR = os.path.join(BASE_DIR, "reports")
HISTORY_PATH = os.path.join(STATE_DIR, "history.json")


def _from_raw(path: str) -> list[Item]:
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    out = []
    for d in data:
        it = Item()
        for k, v in d.items():
            if hasattr(it, k):
                setattr(it, k, v)
        out.append(it)
    return out


def _resolve_editorial(state_dir: str, local_day: str, explicit: str | None):
    """Find today's brief, else carry over the most recent one for up to 3 days.

    Daily deep-research briefs are written by hand. An unattended app run on a
    new day would otherwise silently lose that whole section of the report.
    """
    if explicit:
        return explicit, None
    own = os.path.join(state_dir, f"editorial_{local_day}.json")
    if os.path.isfile(own):
        return own, None
    import glob
    import re
    from datetime import date
    for cand in sorted(glob.glob(os.path.join(state_dir, "editorial_*.json")), reverse=True):
        m = re.search(r"editorial_(\d{4}-\d{2}-\d{2})\.json$", cand)
        if not m:
            continue
        try:
            delta = (date.fromisoformat(local_day) - date.fromisoformat(m.group(1))).days
        except ValueError:
            continue
        if 0 <= delta <= 3:
            return cand, m.group(1)
    return own, None


def run(hours: int = C.DEFAULT_HOURS, report_date: str | None = None,
        offline_from: str | None = None, editorial_path: str | None = None,
        base_dir: str | None = None, verbose: bool = True) -> dict:
    base = base_dir or BASE_DIR
    state_dir = os.path.join(base, "state")
    report_dir = os.path.join(base, "reports")
    history_path = os.path.join(state_dir, "history.json")
    os.makedirs(state_dir, exist_ok=True)

    local_day = report_date or datetime.now().astimezone().strftime("%Y-%m-%d")
    log: list[str] = []

    def say(msg: str):
        log.append(msg)
        if verbose:
            print(f"[BOT RADAR] {msg}", flush=True)

    say(f"Start · report date {local_day} · v{C.AGENT_VERSION}")

    vfx_hours = max(hours, C.VFX_DEFAULT_HOURS)

    # 1. Dual Collection (concurrently in online mode)
    if offline_from:
        raw_items = _from_raw(offline_from)
        meta = {
            "window_start": "", "window_end": utcnow().isoformat(), "hours": hours,
            "raw_total": len(raw_items), "by_channel": {"offline": len(raw_items)},
            "report_date": local_day, "log": [],
        }
        vfx_sibling = os.path.join(os.path.dirname(os.path.abspath(offline_from)), "vfx_raw_items.json")
        if os.path.isfile(vfx_sibling):
            vfx_raw_items = _from_raw(vfx_sibling)
            vfx_channel = {"offline": len(vfx_raw_items)}
            say(f"Offline mode: loaded {len(raw_items)} global items + {len(vfx_raw_items)} VFX items")
        else:
            vfx_raw_items = context.extract_vfx_crossovers(raw_items)
            vfx_channel = {"crossover": len(vfx_raw_items)}
            say(f"Offline mode: loaded {len(raw_items)} global items (derived {len(vfx_raw_items)} VFX crossovers)")
        vfx_meta = {
            "window_start": "", "window_end": meta["window_end"], "hours": vfx_hours,
            "raw_total": len(vfx_raw_items), "by_channel": vfx_channel,
            "report_date": local_day, "log": [],
        }
    else:
        g_log: list[str] = []
        v_log: list[str] = []
        with ThreadPoolExecutor(max_workers=2) as pool:
            f_global = pool.submit(collect_all, hours, g_log)
            f_vfx = pool.submit(collect_vfx_all, vfx_hours, v_log)
            raw_items, meta = f_global.result()
            vfx_raw_items, vfx_meta = f_vfx.result()
        log.extend(g_log)
        log.extend(v_log)
        meta["report_date"] = local_day
        vfx_meta["report_date"] = local_day
        say(f"Collection complete: {len(raw_items)} Global signals + {len(vfx_raw_items)} 3D/VFX signals")

    # 2. Global Tech Pipeline (untouched intelligence logic)
    filtered, dropped = context.filter_relevant(raw_items)
    say(f"Global relevance gate: dropped {dropped} irrelevant signals, kept {len(filtered)}")

    items = context.dedupe(filtered)
    say(f"Global dedupe: {len(filtered)} -> {len(items)} unique events")

    history = context.load_history(history_path)
    memory = context.apply_memory(items, history, local_day)
    say(f"Global memory: {memory['past_entries']} past entries, "
        f"{sum(1 for i in items if not i.is_new)} continuing stories")

    items = context.enrich(items, meta, memory)
    by_id = context.attach_clusters(items)
    items = context.rescore_after_cluster(items, by_id)
    trends = context.build_trends(items, memory, meta)
    say(f"Global clustering: {len(by_id)} clusters · peak importance {trends['max_score']}")

    ed_path, carried_from = _resolve_editorial(state_dir, local_day, editorial_path)
    editorial = analyst.load_editorial(ed_path)
    if editorial.get("deep_dives"):
        if carried_from:
            editorial = dict(editorial)
            editorial["brief"] = (
                f"[Research briefs carried over from {carried_from}; no brief filed for "
                f"{local_day} yet. Context and figures refer to {carried_from}.] "
                + editorial.get("brief", "")
            )
            say(f"Editorial briefs carried over from {carried_from}: {len(editorial['deep_dives'])}")
        else:
            say(f"Editorial briefs loaded: {len(editorial['deep_dives'])}")

    a = analyst.build_analysis(items, by_id, trends, meta, memory, editorial)

    # 3. 3D, VFX & Tech Pipeline (separate memory + studio intelligence)
    crossovers = context.extract_vfx_crossovers(filtered)
    vfx_combined = list(vfx_raw_items) + crossovers
    vfx_filtered, vfx_dropped = context.filter_vfx_relevant(vfx_combined)
    say(f"3D/VFX relevance gate: +{len(crossovers)} crossovers, dropped {vfx_dropped} noise, kept {len(vfx_filtered)}")

    vfx_items = context.dedupe(vfx_filtered)
    say(f"3D/VFX dedupe: {len(vfx_filtered)} -> {len(vfx_items)} unique updates")

    vfx_history_view = {"days": history.get("vfx_days", {})}
    vfx_memory = context.apply_memory(vfx_items, vfx_history_view, local_day)
    vfx_items = context.enrich_vfx(vfx_items, vfx_meta, vfx_memory)
    vfx_by_id = context.attach_vfx_clusters(vfx_items)
    vfx_items = context.rescore_after_cluster(vfx_items, vfx_by_id)
    vfx_trends = context.build_vfx_trends(vfx_items, vfx_memory, vfx_meta)
    say(f"3D/VFX clustering: {len(vfx_by_id)} clusters · peak score {vfx_trends['max_score']}")

    vfx_dossiers = analyst.load_editorial(os.path.join(state_dir, "vfx_briefs.json"))
    vfx_analysis = analyst.build_vfx_analysis(vfx_items, vfx_by_id, vfx_trends, vfx_meta, vfx_memory, vfx_dossiers)

    meta["log"] = list(log)
    a["meta"]["log"] = list(log)
    vfx_meta["log"] = [line for line in log if "[VFX" in line or "3D/VFX" in line]
    a["vfx"] = vfx_analysis

    # 4. Output
    outdir = os.path.join(report_dir, local_day)
    paths = report.write_outputs(a, outdir)
    say(f"Report written: {paths['markdown']}")
    say(f"Dashboard written: {paths['html']}")

    # 5. Persist separate 30-day rolling memory for Global Tech and 3D, VFX & Tech
    history.setdefault("days", {})[local_day] = context.snapshot(items)
    history.setdefault("vfx_days", {})[local_day] = context.snapshot(vfx_items)
    history["updated_at"] = utcnow().isoformat()
    for k in sorted(history["days"].keys())[:-30]:
        history["days"].pop(k, None)
    for k in sorted(history["vfx_days"].keys())[:-30]:
        history["vfx_days"].pop(k, None)
    context.save_history(history_path, history)
    say(f"Memory updated: {history_path} ({len(history['days'])} global days, {len(history['vfx_days'])} vfx days)")

    # 6. Run log
    os.makedirs(os.path.join(base, "logs"), exist_ok=True)
    with open(os.path.join(base, "logs", f"run_{local_day}.log"), "w", encoding="utf-8") as f:
        f.write("\n".join(log) + "\n")

    return {
        "paths": paths,
        "stats": a["stats"],
        "vfx_stats": vfx_analysis["stats"],
        "top": [s["headline"] for s in a["top_stories"][:5]],
        "vfx_top": [s["headline"] for s in vfx_analysis["top_stories"][:5]],
        "report_date": local_day,
        "log": log,
    }
