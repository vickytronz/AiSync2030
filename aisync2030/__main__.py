# -*- coding: utf-8 -*-
"""CLI entry point: python3 -m aisync2030 run [options]"""
from __future__ import annotations

import argparse
import json
import sys

from . import config as C


def main(argv=None):
    p = argparse.ArgumentParser(
        prog="botradar",
        description="BOT RADAR — realtime Global Tech + 3D, VFX & Tech intelligence collection, analysis and daily reports",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""Examples:
  python3 -m aisync2030 run                         # run once now (Global 30h + VFX 168h)
  python3 -m aisync2030 run --hours 24              # custom global collection window
  python3 -m aisync2030 run --date 2026-12-07       # set report date
  python3 -m aisync2030 run --editorial state/editorial_2026-11-06.json
  python3 -m aisync2030 run --offline-from reports/2026-12-07/raw_items.json
  python3 -m aisync2030 sources                     # list Global & 3D/VFX sources
  python3 -m aisync2030 doctor                      # check channel connectivity
  python3 -m aisync2030 serve --port 8000           # auto-updating web app
""")
    sub = p.add_subparsers(dest="cmd")

    r = sub.add_parser("run", help="run the dual intelligence pipeline once")
    r.add_argument("--hours", type=int, default=C.DEFAULT_HOURS,
                   help="global collection window in hours (default 30; VFX min 168h)")
    r.add_argument("--date", help="report date YYYY-MM-DD (default: local today)")
    r.add_argument("--editorial", help="path to editorial deep-research JSON")
    r.add_argument("--offline-from", help="re-render from an existing raw_items.json (no network)")
    r.add_argument("--base-dir", help="project root (default: script directory)")
    r.add_argument("--quiet", action="store_true", help="suppress progress output")
    r.add_argument("--json", action="store_true", help="print the run summary as JSON")

    sub.add_parser("sources", help="list all Global Tech and 3D, VFX & Tech sources")
    sub.add_parser("doctor", help="check collector channel connectivity")

    s = sub.add_parser("serve", help="run the auto-updating web app")
    s.add_argument("--port", type=int, default=0, help="port (default: PORT env or 8000)")
    s.add_argument("--hours", type=int, default=C.DEFAULT_HOURS,
                   help="global collection window in hours (default 30)")

    b = sub.add_parser("build-site", help="build static live-updating web app bundle for GitHub Pages")
    b.add_argument("--out", default="_site", help="output directory (default: _site)")
    b.add_argument("--hours", type=int, default=C.DEFAULT_HOURS,
                   help="global collection window in hours (default 30)")
    b.add_argument("--offline-from", help="optional path to raw_items.json for offline build")

    args = p.parse_args(argv)
    cmd = args.cmd or "run"

    if cmd == "serve":
        from .app import serve
        return serve(port=args.port or None, hours=args.hours)

    if cmd == "build-site":
        from .app import build_site
        res = build_site(out_dir=args.out, hours=args.hours, offline_from=args.offline_from)
        print(f"[BOT RADAR] Static live site built at {res['out_dir']} "
              f"(date={res['report_date']}, updated={res['updated_at']})")
        return 0

    if cmd == "sources":
        print(f"{C.AGENT_NAME} v{C.AGENT_VERSION} · Source registry\n")
        print("Global Tech RSS:")
        for src in C.RSS_SOURCES:
            print(f"  [{src['id']:<16}] {src['name']:<26} authority {src['authority']:.2f}  {src['url']}")
        print(f"\n  Google News queries: {len(C.GOOGLE_NEWS_QUERIES)} / "
              f"HN queries: {len(C.HN_QUERIES)} / arXiv: 1\n")
        print("3D, VFX & Tech RSS:")
        for src in C.VFX_RSS_SOURCES:
            tag = "native" if src.get("trusted_vfx") else "filtered"
            print(f"  [{src['id']:<18}] {src['name']:<26} authority {src['authority']:.2f} ({tag})  {src['url']}")
        print(f"\n  VFX Google News queries: {len(C.VFX_GOOGLE_NEWS_QUERIES)} / "
              f"VFX HN queries: {len(C.VFX_HN_QUERIES)} / arXiv cs.GR+CV: 1")
        return 0

    if cmd == "doctor":
        from .collectors import fetch
        print(f"{C.AGENT_NAME} v{C.AGENT_VERSION} · Connectivity check\n")
        urls = [
            ("Google News (Global)", "https://news.google.com/rss/search?q=AI+when%3A1d&hl=en-US&gl=US&ceid=US:en"),
            ("Google News (3D/VFX)", "https://news.google.com/rss/search?q=%22Gaussian+Splatting%22+when%3A7d&hl=en-US&gl=US&ceid=US:en"),
            ("Hacker News", "https://hn.algolia.com/api/v1/search_by_date?query=AI&hitsPerPage=1"),
            ("arXiv (Global)", "https://export.arxiv.org/api/query?search_query=cat:cs.AI&max_results=1"),
            ("arXiv (Graphics/CV)", "https://export.arxiv.org/api/query?search_query=cat:cs.GR&max_results=1"),
        ]
        seen_urls = {u for _, u in urls}
        for s_item in C.RSS_SOURCES + C.VFX_RSS_SOURCES:
            if s_item["url"] not in seen_urls:
                seen_urls.add(s_item["url"])
                urls.append((s_item["name"], s_item["url"]))
        ok = 0
        for name, url in urls:
            data = fetch(url, timeout=12)
            flag = "OK " if data else "FAIL"
            ok += bool(data)
            print(f"  [{flag}] {name:<28} {len(data) if data else 0} bytes")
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
        print(f"[BOT RADAR] Run failed: {type(exc).__name__}: {exc}", file=sys.stderr)
        import traceback
        traceback.print_exc()
        return 2
    if getattr(args, "json", False):
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        vs = result.get("vfx_stats") or {}
        print("\n" + "=" * 66)
        print(f"  {C.AGENT_NAME} v{C.AGENT_VERSION} · report date {result['report_date']} complete")
        print(f"  Global Tech   : raw {result['stats']['raw']} -> unique {result['stats']['unique']} "
              f"-> clusters {result['stats']['clusters']}")
        print(f"  3D, VFX & Tech: raw {vs.get('raw', 0)} -> unique {vs.get('unique', 0)} "
              f"-> clusters {vs.get('clusters', 0)} ({vs.get('papers', 0)} papers)")
        print("  Global Tech Top 5:")
        for i, h in enumerate(result["top"], 1):
            print(f"    {i}. {h[:88]}")
        if result.get("vfx_top"):
            print("  3D, VFX & Tech Top 5:")
            for i, h in enumerate(result["vfx_top"], 1):
                print(f"    {i}. {h[:88]}")
        print("=" * 66)
    return 0


if __name__ == "__main__":
    sys.exit(main())
