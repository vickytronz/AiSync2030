# -*- coding: utf-8 -*-
"""CLI entry point: python3 -m aisync2030 run [options]"""
from __future__ import annotations

import argparse
import json
import sys

from . import config as C


def main(argv=None):
    p = argparse.ArgumentParser(
        prog="aisync2030",
        description="AiSync2030 — realtime AI & tech intelligence collection, analysis and daily reports",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""Examples:
  python3 -m aisync2030 run                         # run once now (last 30 hours)
  python3 -m aisync2030 run --hours 24             # exact 24-hour window
  python3 -m aisync2030 run --date 2026-11-06      # set report date
  python3 -m aisync2030 run --editorial state/editorial_2026-11-06.json
  python3 -m aisync2030 run --offline-from reports/2026-11-06/raw_items.json
  python3 -m aisync2030 sources                    # list sources
  python3 -m aisync2030 doctor                    # check channel connectivity
  python3 -m aisync2030 serve --port 8000        # auto-updating web app
""")
    sub = p.add_subparsers(dest="cmd")

    r = sub.add_parser("run", help="run the full pipeline once")
    r.add_argument("--hours", type=int, default=C.DEFAULT_HOURS,
                   help="collection window in hours (default 30)")
    r.add_argument("--date", help="report date YYYY-MM-DD (default: local today)")
    r.add_argument("--editorial", help="path to editorial deep-research JSON")
    r.add_argument("--offline-from", help="re-render from an existing raw_items.json (no network)")
    r.add_argument("--base-dir", help="project root (default: script directory)")
    r.add_argument("--quiet", action="store_true", help="suppress progress output")
    r.add_argument("--json", action="store_true", help="print the run summary as JSON")

    sub.add_parser("sources", help="list all sources")
    sub.add_parser("doctor", help="check collector channel connectivity")

    s = sub.add_parser("serve", help="run the auto-updating web app")
    s.add_argument("--port", type=int, default=0, help="port (default: PORT env or 8000)")
    s.add_argument("--hours", type=int, default=C.DEFAULT_HOURS,
                   help="collection window in hours (default 30)")

    args = p.parse_args(argv)
    cmd = args.cmd or "run"

    if cmd == "serve":
        from .app import serve
        return serve(port=args.port or None, hours=args.hours)

    if cmd == "sources":
        print(f"{C.AGENT_NAME} v{C.AGENT_VERSION} · Source registry\n")
        for src in C.RSS_SOURCES:
            print(f"  [{src['id']:<16}] {src['name']:<26} authority {src['authority']:.2f}  {src['url']}")
        print(f"\n  Google News queries: {len(C.GOOGLE_NEWS_QUERIES)} / "
              f"HN queries: {len(C.HN_QUERIES)} / arXiv: 1")
        return 0

    if cmd == "doctor":
        from .collectors import fetch
        print(f"{C.AGENT_NAME} · Connectivity check\n")
        urls = [("Google News", "https://news.google.com/rss/search?q=AI+when%3A1d&hl=en-US&gl=US&ceid=US:en"),
                ("Hacker News", "https://hn.algolia.com/api/v1/search_by_date?query=AI&hitsPerPage=1"),
                ("arXiv", "https://export.arxiv.org/api/query?search_query=cat:cs.AI&max_results=1")]
        urls += [(s["name"], s["url"]) for s in C.RSS_SOURCES]
        ok = 0
        for name, url in urls:
            data = fetch(url, timeout=12)
            flag = "OK " if data else "FAIL"
            ok += bool(data)
            print(f"  [{flag}] {name:<26} {len(data) if data else 0} bytes")
        print(f"\n  {ok}/{len(urls)} channels available")
        return 0 if ok else 1

    # run
    from .agent import run
    kwargs = {}
    if hasattr(args, "hours"):
        kwargs.update(hours=args.hours, report_date=args.date,
                      editorial_path=args.editorial, offline_from=args.offline_from,
                      base_dir=args.base_dir, verbose=not args.quiet)
    try:
        result = run(**kwargs)
    except Exception as exc:
        print(f"[AiSync2030] Run failed: {type(exc).__name__}: {exc}", file=sys.stderr)
        import traceback
        traceback.print_exc()
        return 2
    if getattr(args, "json", False):
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print("\n" + "=" * 62)
        print(f"  {C.AGENT_NAME} · report date {result['report_date']} complete")
        print(f"  raw {result['stats']['raw']} -> unique {result['stats']['unique']} "
              f"-> story clusters {result['stats']['clusters']}")
        print("  Top 5 stories:")
        for i, h in enumerate(result["top"], 1):
            print(f"    {i}. {h[:88]}")
        print("=" * 62)
    return 0


if __name__ == "__main__":
    sys.exit(main())
