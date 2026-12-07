# Contributing to BOT RADAR

Thanks for taking the time to contribute to **BOT RADAR** (repository `vickytronz/AiSync2030`, module `aisync2030`). This project keeps a deliberately small surface area: **Python 3.9+ standard library only**, no build step, and self-contained inline SVG/HTML/JS output.

## Ground rules

1. **Keep it dependency-free.** Please don't add third-party imports to
   `aisync2030/`. If a feature genuinely needs one, open an issue first.
2. **Keep outputs English.** All UI strings, report copy, log messages and
   filenames are English. Chinese terms already in `config.py` / `analyst.py`
   are *detection patterns* for matching Chinese-language sources, not
   interface text. See `INCLUDE_CJK_HEADLINES` in `config.py`.
3. **Never commit generated data.** `reports/`, `logs/` and
   `state/history.json` are gitignored. `state/editorial_*.json` and
   `state/vfx_briefs.json` are the committed research/technical dossier inputs.
4. **Never commit credentials.** There are none today; keep it that way.

## Local setup

```bash
git clone https://github.com/vickytronz/AiSync2030.git
cd AiSync2030
python3 -m aisync2030 doctor       # probe Global + 3D/VFX source connectivity
python3 -m aisync2030 run --hours 30
```

The run writes to `reports/<date>/`. To re-render a report without touching the
network (useful when iterating on `report.py` or `vfx_report.py`):

```bash
python3 -m aisync2030 run --offline-from reports/<date>/raw_items.json
```

## Where to make changes

| Goal | File |
|---|---|
| Add or reweight Global or 3D/VFX sources, entities, radar nodes, or evolution waves | `aisync2030/config.py` |
| Change how feeds/APIs are fetched and parsed | `aisync2030/collectors.py` |
| Change dedupe, relevance gates, clustering, memory or scoring | `aisync2030/context.py` |
| Change Global assessments or Artist/Supervisor/Tech Head synthesis | `aisync2030/analyst.py` |
| Change 3D/VFX SVG charts, pipeline map, or studio dashboard | `aisync2030/vfx_report.py` |
| Change opening hub, Global HTML/Markdown report, or flash cards | `aisync2030/report.py` |
| Change the web app or live refresh badge | `aisync2030/app.py` |
| Add a CLI flag | `aisync2030/__main__.py` |

Everything is data-driven where possible: prefer adding an entry to a config
table over hard-coding a special case.

## Before opening a PR

- `python3 -m aisync2030 doctor` — verify channel health (note some sites rate-limit CI).
- `python3 -m aisync2030 run --hours 30` — confirm both Global Tech and 3D, VFX & Tech generate cleanly.
- Open `reports/<date>/BOT_RADAR_Daily_<date>.html` and verify the opening hub, view switching, SVG infographics, and flash cards work without console errors.
- Check that the report contains no CJK characters if you changed collection or filtering logic.
- If you changed behaviour, update `README.md` and `docs/TECHNICAL.md`.

## Reporting a problem

Include the run log (`logs/run_<date>.log`), your Python version, and — if the
issue is about a specific story — the `raw_items.json` or `vfx_raw_items.json` entry for it.
