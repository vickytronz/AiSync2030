# Contributing to AiSync2030

Thanks for taking the time to contribute. This project has a deliberately small
surface area: **Python 3.9+ standard library only**, no build step, no service
to provision.

## Ground rules

1. **Keep it dependency-free.** Please don't add third-party imports to
   `aisync2030/`. If a feature genuinely needs one, open an issue first.
2. **Keep outputs English.** All UI strings, report copy, log messages and
   filenames are English. Chinese terms already in `config.py` / `analyst.py`
   are *detection patterns* for matching Chinese-language sources, not
   interface text. See `INCLUDE_CJK_HEADLINES` in `config.py`.
3. **Never commit generated data.** `reports/`, `logs/` and
   `state/history.json` are gitignored. `state/editorial_*.json` is the one
   exception — it is a hand-authored research brief, not machine output.
4. **Never commit credentials.** There are none today; keep it that way.

## Local setup

```bash
git clone https://github.com/vickytronz/AiSync2030.git
cd AiSync2030
python3 -m aisync2030 doctor       # probe source connectivity
python3 -m aisync2030 run --hours 24
```

The run writes to `reports/<date>/`. To re-render a report without touching the
network (useful when iterating on `report.py`):

```bash
python3 -m aisync2030 run --offline-from reports/<date>/raw_items.json
```

## Where to make changes

| Goal | File |
|---|---|
| Add or reweight a source, entity, keyword or scoring rule | `aisync2030/config.py` |
| Change how feeds/APIs are fetched and parsed | `aisync2030/collectors.py` |
| Change dedupe, clustering, classification, memory or scoring | `aisync2030/context.py` |
| Change the written assessments | `aisync2030/analyst.py` |
| Change the Markdown / HTML report or flash cards | `aisync2030/report.py` |
| Change the web app or refresh behaviour | `aisync2030/app.py` |
| Add a CLI flag | `aisync2030/__main__.py` |

Everything is data-driven where possible: prefer adding an entry to a config
table over hard-coding a special case.

## Before opening a PR

- `python3 -m aisync2030 doctor` — note any channels that are down (many are
  rate-limited from CI; that is expected).
- `python3 -m aisync2030 run --hours 24` — confirm a report is produced.
- Open the generated HTML and confirm the flash cards expand and collapse.
- Check that the report contains no CJK characters if you changed collection
  or filtering logic.
- If you changed behaviour, update `README.md`.

## Reporting a problem

Include the run log (`logs/run_<date>.log`), your Python version, and — if the
issue is about a specific story — the `raw_items.json` entry for it. Please
don't paste full HTML reports into issues; link a gist instead.

## A note on content

AiSync2030 aggregates and summarises public headlines. Its "assessment" and
"implications" text is rule-driven analytical judgement, **not** a quote from
any source and not fact-checked reporting. Always open the original article
before citing anything from a report.
