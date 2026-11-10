<div align="center">

# AiSync2030

**Realtime AI & Tech Intelligence — a daily context report that writes itself.**

![Python](https://img.shields.io/badge/python-3.9%2B-blue?logo=python&logoColor=white)
![Dependencies](https://img.shields.io/badge/dependencies-0-brightgreen)
![License](https://img.shields.io/badge/license-MIT-green)
![Status](https://img.shields.io/badge/status-self--updating-blueviolet)

[**Open the live app**](https://ad66a5036d37fb469.apps.workbuddy.host/?sharecode=NLIU37QCOR) ·
[**Product page**](docs/index.html) ·
[**Report a problem**](https://github.com/vickytronz/AiSync2030/issues)

</div>

---

AiSync2030 is a locally runnable, daily-schedulable AI intelligence agent. It is
**not a news aggregator**: it merges the day's public signals into **storylines**,
builds **cross-day contextual memory**, assigns **importance and confidence
scores**, and produces a daily report with written assessment that traces back
to the original sources.

Open the web app and it refreshes itself. No account, no signup, nothing to
install, no third-party dependencies — just the Python standard library.

![AiSync2030 dashboard](docs/screenshot.png)

<details>
<summary><b>What you're looking at</b></summary>

The generated HTML dashboard: KPI strip, executive summary, and click-to-expand
flash cards. Each card reveals the verified signals, context, assessment,
implications, score breakdown and source links for one storyline.

</details>

---

## Contents

- [Why it exists](#why-it-exists)
- [Quick start](#quick-start)
- [Web app (auto-updating)](#web-app-auto-updating)
- [How it works](#how-it-works)
- [Interactive flash cards](#interactive-flash-cards)
- [Report structure](#report-structure)
- [Daily automation](#daily-automation)
- [Customisation](#customisation)
- [Repository layout](#repository-layout)
- [Limitations](#limitations)
- [Contributing](#contributing)
- [License](#license)

---

## Why it exists

Following AI news means watching a dozen feeds, reading the same story five
times, and still missing *why it matters*. AiSync2030 does the connective work:

| Problem | What the agent does |
|---|---|
| The same launch is covered by 10 outlets | Title-fingerprint dedupe + story clustering → **1 storyline, 10 sources** |
| You can't tell what's actually important | Two-pass scoring: source authority × corroboration × entities × signals × freshness × community heat × novelty |
| You lose the thread between days | 30-day rolling memory marks `NEW · first sighting` vs `TRACKING · day N`, links prior coverage, and surfaces rising entities |
| Summaries read like analysis, and vice versa | **Facts** and **assessment** are kept in strictly separate blocks |
| Google News fuzzy matching drags in junk | A relevance gate plus hard noise patterns drop unrelated press releases and retail stock-tip listicles |
| You have to remember to check | Refresh-on-open, 30-minute background refresh, and a "New update ready" prompt |

A reference live run: **1,410** raw signals → relevance gate → **1,132** unique
events → **915** story clusters → **8** deep-research briefs, across 300+ sources.
Numbers vary day to day; see `reports/<date>/analysis.json` after your own run.

> **Language:** all UI, report copy, logs and filenames are English.
> Chinese-language Google News queries are still collected for coverage, but
> their original headlines are excluded from the report by default so the
> dashboard reads as one consistent English document. Set
> `INCLUDE_CJK_HEADLINES = True` in `aisync2030/config.py` to keep them verbatim.
> (Chinese terms remaining in `config.py` / `analyst.py` are *detection
> patterns* for matching Chinese-language sources, not interface text.)

---

## Quick start

Requires **Python 3.9+**. Nothing to install.

```bash
git clone https://github.com/vickytronz/AiSync2030.git
cd AiSync2030

python3 -m aisync2030 doctor              # probe source connectivity
python3 -m aisync2030 sources             # list the source registry
python3 -m aisync2030 run                 # run once now (last 30 hours)
python3 -m aisync2030 run --hours 24      # exact 24-hour window
```

Or install it as a command (`pip install .` gives you `aisync2030 run`,
`aisync2030 serve`, etc.).

Output folder `reports/<date>/`:

| File | Purpose |
|---|---|
| `AiSync2030_Daily_<date>.html` | **Primary review interface**: dashboard, KPIs, click-to-expand flash cards, searchable full index |
| `AiSync2030_Daily_<date>.md` | Archive-ready / diffable / knowledge-base-friendly full text |
| `analysis.json` | Structured analysis for downstream systems |
| `raw_items.json` | All raw items with score breakdown, entities and clusters; supports offline re-rendering |

You can also run `./run_daily.sh 24`. `reports/`, `logs/` and
`state/history.json` are gitignored — they are regenerated on every run.

---

## Web app (auto-updating)

If you just want to **open an app and see the latest updates**, this is the mode
to use:

```bash
./start_app.sh                              # http://localhost:8000
# or
python3 -m aisync2030 serve --port 8000
```

Then open `http://localhost:8000` in a browser.

What happens automatically:

- **On open** — if the data is older than 60 seconds, the app pulls live sources
  in the background (~6 s), then reloads and shows the freshly generated report.
  A green badge shows exactly when the data was last updated.
- **While open** — a background thread refreshes every 30 minutes. Instead of
  yanking the page away mid-read, the badge offers "New update ready — click to load".
- **Refresh now** — forces an immediate live pull at any time.
- **Graceful offline** — if a pull fails, the last saved report stays fully
  readable and the badge turns red.

| Endpoint | Purpose |
|---|---|
| `GET /` | Dashboard with the live-update bar |
| `GET /api/status` | `last_run`, `report_date`, `refreshing`, `stale`, `stats`, `error` |
| `POST /api/refresh` | Trigger a background run; `?force=1` bypasses the debounce |
| `GET /health` | Readiness probe |

Config: `PORT` env var (default `8000`), `--hours` (collection window, default
30). The service binds `0.0.0.0`, uses only the standard library, and deploys
as a single-port web app — no WSGI server, no database, no build step.

> The live demo linked at the top is hosted outside this repo and uses a
> `?sharecode=...` link. If you fork this project, point the badge at your own
> deployment instead.

---

## How it works

### Collection layer — 4 concurrent channels, graceful per-channel degradation

| Channel | Content | Role |
|---|---|---|
| Official / major media RSS | OpenAI, Google AI, DeepMind, NVIDIA, MIT Tech Review, TechCrunch, The Verge, WIRED, Hugging Face, GitHub, VentureBeat, Ars Technica | First-party authoritative sources |
| Google News RSS × 12 queries | Model releases / agents / chips / funding / regulation / safety / research + 4 Chinese-language queries | Recency, long-tail outlets, cross-source corroboration |
| Hacker News Algolia API × 7 queries | stories + points + comments | Early technical signals, community heat |
| arXiv API | newest cs.AI / cs.CL / cs.LG / cs.CV submissions | Research frontier |

Every run re-fetches from the network. `--hours 1` gives near-realtime rolling
refresh; `--hours 30` suits a daily report. All four channels run concurrently;
if one rate-limits or 404s, it is logged and the other three still produce a
complete report.

### Context engine — the core

1. **Relevance gate** — a title-level AI/tech term test plus hard noise patterns
   remove off-topic press releases and stock-tip listicles before anything else.
2. **Title fingerprint dedupe** — one event covered by 10 outlets becomes 1
   event with 10 sources, not 10 duplicate headlines.
3. **Entity recognition & multi-label classification** — a lexicon of companies,
   models and institutions; 10 domains (models, research, open source,
   products, infrastructure, business, policy, safety, robotics, industry).
4. **Story clustering** — entity inverted index + rare-token inverted index +
   numeric anchors (e.g. `948`, `770B`) merge different phrasings of the same
   event; cluster-level domain voting prevents assessment mismatch. Anti-drift
   pruning keeps unrelated headlines from chaining onto a cluster.
5. **Historical memory** (`state/history.json`) — rolling 30-day snapshots.
   Marks each item **NEW · first sighting** or **TRACKING · day N**, links prior
   coverage, and computes **rising entities** (today's frequency / 3-day baseline).
6. **Two-pass scoring** — first by source authority × corroboration × key
   entities × event signals × freshness × community heat × novelty × tracking
   depth; then a second-pass bonus for how many independent sources cover the
   same story cluster.
7. **Assessment generation** — **facts** (source-derived) and **assessment**
   (why it matters / near-mid-long-term implications / background / confidence)
   are kept in strictly separate blocks so analysis is never read as news.

### Deep-research injection (editorial)

`state/editorial_<date>.json` is an optional "research desk" layer: written
from live retrieval and primary-source reading, it adds the **causal chains,
exact figures, definitional caveats and citations** that automated summaries
lack. Headline cards link automatically to the matching deep dive.

```bash
python3 -m aisync2030 run --editorial state/editorial_2026-11-06.json
```

Without the flag the agent auto-discovers `state/editorial_<today>.json`. If no
brief has been filed for a new day (normal for an unattended app run), it
carries over the most recent brief for up to 3 days and labels the source date
in the report, so the deep-research deck never silently disappears. If no brief
exists at all, the report still renders normally.

---

## Interactive flash cards

Both the **Today's Headlines** and **Deep Research Briefs** sections render as
flash-card decks in the HTML dashboard.

- **Click any card** to expand it and reveal the detailed news: verified
  signals, context & continuity, assessment, implications, score breakdown,
  corroboration and source links.
- **Expand all / Collapse all** buttons sit above the deck.
- **Keyboard accessible**: cards are real `<button>` elements with
  `aria-expanded` / `aria-controls`; Tab to a card, then Enter or Space to
  toggle. Focus gets a visible outline.
- **Deep links**: opening `#fc-3` (or `#ed-2`) in the URL auto-expands and
  scrolls to that card.
- Animation uses a CSS `max-height` transition; a resize handler recomputes
  heights for open cards so nothing gets clipped.
- The Markdown companion keeps every card expanded for archiving and diffing,
  and includes a **Flash Card Index** table at the top.

---

## Report structure

| Section | Content |
|---|---|
| 0 At a Glance | 8 KPIs, collection channels, executive summary, flash card index |
| 1 Today's Headlines | Top 8 storylines: multi-source facts / context / why it matters / implications / corroboration / links / related deep dive |
| 2 Deep Research Briefs | Sourced assessments from the editorial layer |
| 3 Domain Landscape | 10 domain tables |
| 4 Research Frontier | New arXiv submissions (title + abstract + authors + category) |
| 5 Community Pulse | Hacker News heat ranking |
| 6 Trend Signals | Domain heat, rising entities, top entities, region / channel distribution |
| 7 Watchlist | Unconfirmed / forward-looking leads (upcoming, reportedly, planned, expected) |
| 8 Risk Signals | Bubble, restriction, vulnerability, loss signals |
| 9 Full Item Index | Every event, live-filterable in HTML |
| 10 Methodology | Scoring formula, source list, run log, **limitations** |

---

## Daily automation

### Option A — GitHub Actions (included, zero setup)

`.github/workflows/daily.yml` runs the agent every day at 06:00 UTC and uploads
the generated report as a downloadable artifact (kept 14 days). Enable Actions
on your fork and it starts working; `workflow_dispatch` lets you trigger a run
manually from the Actions tab.

```yaml
on:
  schedule:
    - cron: '0 6 * * *'
  workflow_dispatch:
```

### Option B — cron on your own machine

```bash
crontab -e
# see deploy/crontab.example — adjust the path if your clone lives elsewhere
0 8 * * * $HOME/AiSync2030/run_daily.sh 24
```

Logs go to `logs/cron.log` and `logs/run_<date>.log`.

### Option C — manual trigger

`python3 -m aisync2030 run --hours 6` is good for a quick intraday refresh.

### Option D — GitHub Pages for the product page

`docs/index.html` is a standalone marketing page (no external assets). In repo
**Settings → Pages**, set the source to `main` / `docs` and GitHub will serve it
at `https://vickytronz.github.io/AiSync2030/`. Remember to point its CTA
buttons at your own deployment.

---

## Customisation

All rules are data-driven; changing configuration rarely requires changing code:

| File | What you can change |
|---|---|
| `aisync2030/config.py` | Source registry & authority weights, Google News queries, entity lexicon, domain keywords, signal weights, scoring weights, time window, `INCLUDE_CJK_HEADLINES` / `HARD_NOISE_PATTERNS` |
| `state/editorial_<date>.json` | Assessments, facts, sources, match keywords |
| `aisync2030/analyst.py` | "Why it matters / implications" templates per domain |
| `aisync2030/report.py` | Report layout, HTML theme, flash-card behaviour |

Add a source by appending one `{id, name, url, authority, region, kind}` entry
to `RSS_SOURCES`.

Offline re-render (no network, useful when iterating on layout):

```bash
python3 -m aisync2030 run --offline-from reports/<date>/raw_items.json
```

---

## Repository layout

```
AiSync2030/
├── README.md                       this file
├── LICENSE                         MIT
├── CONTRIBUTING.md                 contribution guide
├── pyproject.toml                  package metadata / `aisync2030` CLI
├── .gitignore                      excludes generated reports, logs, memory
├── .github/workflows/daily.yml     scheduled daily briefing
├── docs/
│   ├── index.html                  standalone product / GitHub Pages site
│   └── screenshot.png              dashboard preview
├── app.py                          web app entry point
├── start_app.sh                    launch the auto-updating web app
├── run_daily.sh                    daily run entry point
├── requirements.txt                zero-dependency note
├── deploy/crontab.example          cron examples
├── aisync2030/
│   ├── config.py                   sources / taxonomy / entities / weights
│   ├── model.py                    unified data model & helpers
│   ├── collectors.py               live collection (4 concurrent channels)
│   ├── context.py                  dedupe / entities / classify / cluster / memory / score
│   ├── analyst.py                  assessment generation & editorial merge
│   ├── report.py                   Markdown + interactive HTML renderer
│   ├── agent.py                    orchestrator
│   ├── app.py                      auto-updating web app (HTTP + refresh scheduler)
│   └── __main__.py                 CLI (run / serve / sources / doctor)
├── state/
│   ├── editorial_2026-11-06.json   example deep-research injection (committed)
│   └── history.json                30-day rolling memory (gitignored)
├── reports/<date>/                 generated Markdown / HTML / JSON (gitignored)
└── logs/                           run and schedule logs (gitignored)
```

---

## Limitations

- Collection depends on public RSS / APIs. Rate limiting, layout changes or
  paywalls can remove a channel; the run log marks it and the report degrades
  gracefully instead of aborting.
- Automated summaries are mostly **title-level** and are not individually
  fact-checked — **open the original before citing**.
- "Assessment / implications" is rule-driven analytical judgement, not a quote
  from any source, and is not investment advice.
- Items marked **Watchlist** contain reportedly / in talks / preview wording
  and **must not be cited as established fact**.
- On the first run historical memory is empty, so "continuing stories = 0" and
  "rising entities = none". After 3–7 consecutive days, cross-day context and
  entity trends become substantially more accurate.
- Some figures in the deep-research briefs come from second-hand citations in
  aggregated digests (marked in the sources). Different outlets may use
  different accounting bases for the same company's revenue; the report
  presents both rather than force-reconciling them.
- **Original headlines are kept verbatim** for English-language sources.
  Chinese-language headlines are excluded by default so the report reads as
  one consistent English document — this trades away ~18% of raw
  Chinese-market items (mostly stock/price listicles) but the underlying Chinese
  queries still feed entity and cluster matching. Set `INCLUDE_CJK_HEADLINES =
  True` in `aisync2030/config.py` to restore full verbatim coverage.

---

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). Short version: keep it
dependency-free, keep outputs English, never commit generated data or
credentials.

## License

[MIT](LICENSE) © 2026 AiSync2030 contributors.

---

<div align="center">

**Open it. It's already updated.**

</div>
