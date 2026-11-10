# -*- coding: utf-8 -*-
"""AiSync2030 orchestrator: collect -> context -> analysis -> report -> memory."""
from __future__ import annotations

import json
import os
from datetime import datetime

from . import analyst, config as C, context, report
from .collectors import collect_all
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
            print(f"[AiSync2030] {msg}", flush=True)

    say(f"Start · report date {local_day} · v{C.AGENT_VERSION}")

    # 1. Collection
    if offline_from:
        raw_items = _from_raw(offline_from)
        meta = {
            "window_start": "", "window_end": utcnow().isoformat(), "hours": hours,
            "raw_total": len(raw_items), "by_channel": {"offline": len(raw_items)},
            "report_date": local_day, "log": [],
        }
        say(f"Offline mode: loaded {len(raw_items)} items from {offline_from}")
    else:
        raw_items, meta = collect_all(hours=hours, log=log)
        meta["report_date"] = local_day
        say(f"Collection complete: {len(raw_items)} raw signals")

    # 2. Relevance gate (drop unrelated press releases from fuzzy Google News matching)
    filtered, dropped = context.filter_relevant(raw_items)
    say(f"Relevance gate: dropped {dropped} irrelevant signals, kept {len(filtered)}")

    # 3. Dedupe
    items = context.dedupe(filtered)
    say(f"Fingerprint dedupe: {len(filtered)} -> {len(items)} unique events")

    # 4. Historical memory (must run before enrich, novelty feeds the score)
    history = context.load_history(history_path)
    memory = context.apply_memory(items, history, local_day)
    say(f"Memory match: {memory['past_entries']} historical entries, "
        f"{sum(1 for i in items if not i.is_new)} continuing stories identified")

    # 5. Enrichment, clustering, second scoring pass
    items = context.enrich(items, meta, memory)
    by_id = context.attach_clusters(items)
    items = context.rescore_after_cluster(items, by_id)
    trends = context.build_trends(items, memory, meta)
    say(f"Story clustering: {len(by_id)} clusters · peak importance {trends['max_score']}")

    # 6. Editorial deep-research briefs (optional injection)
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
            say(f"Editorial briefs carried over from {carried_from}: "
                f"{len(editorial['deep_dives'])}")
        else:
            say(f"Editorial briefs loaded: {len(editorial['deep_dives'])}")

    # 7. Build analysis
    a = analyst.build_analysis(items, by_id, trends, meta, memory, editorial)
    meta["log"] = list(log)
    a["meta"]["log"] = list(log)

    # 8. Output
    outdir = os.path.join(report_dir, local_day)
    paths = report.write_outputs(a, outdir)
    say(f"Report written: {paths['markdown']}")
    say(f"Dashboard written: {paths['html']}")

    # 9. Persist memory
    history.setdefault("days", {})[local_day] = context.snapshot(items)
    history["updated_at"] = utcnow().isoformat()
    for k in sorted(history["days"].keys())[:-30]:   # keep the last 30 days
        history["days"].pop(k, None)
    context.save_history(history_path, history)
    say(f"Memory updated: {history_path} ({len(history['days'])} days)")

    # 10. Run log
    os.makedirs(os.path.join(base, "logs"), exist_ok=True)
    with open(os.path.join(base, "logs", f"run_{local_day}.log"), "w", encoding="utf-8") as f:
        f.write("\n".join(log) + "\n")

    return {"paths": paths, "stats": a["stats"], "top": [s["headline"] for s in a["top_stories"][:5]],
            "report_date": local_day, "log": log}
