<div align="center">

# BOT RADAR (v1.2)

**Your dual-stream AI & studio tech radar: Global Tech + 3D, VFX & Tech. Already updated when you open it.**

![Version](https://img.shields.io/badge/version-v1.2-0ea5e9)
![Python](https://img.shields.io/badge/python-3.9%2B-blue?logo=python&logoColor=white)
![Dependencies](https://img.shields.io/badge/dependencies-0-brightgreen)
![License](https://img.shields.io/badge/license-MIT-green)

[**Open the live app**](https://vickytronz.github.io/AiSync2030/) ·
[**Full documentation**](docs/TECHNICAL.md) ·
[**Product page**](https://vickytronz.github.io/AiSync2030/about.html)

</div>

![BOT RADAR dashboard](docs/screenshot.png)

---

## What is BOT RADAR?

**BOT RADAR** (formerly AiSync2030, hosted in `vickytronz/AiSync2030` with backwards-compatible `aisync2030` CLI/package entry points) runs two coordinated intelligence streams side-by-side:

1. **Global Tech** — Consolidates worldwide AI & tech coverage into ranked storylines, separates sourced facts from analytical assessments, remembers 30 days of prior runs, and tracks rising entities, research, community heat, watchlists, and risks.
2. **3D, VFX & Tech** — A dedicated studio intelligence hub tailored for **Artists, VFX & CG Supervisors, and Technical Heads** covering 3D & Neural Geometry (Gaussian Splatting, text/image-to-3D, PBR), VFX & Simulation, Animation & Digital Humans, Generative Video & World Models, Compositing & Roto (CopyCat, SAM 2, relighting), and OpenUSD / DCC Pipelines — complete with interactive SVG charts, a 7-stage Studio Pipeline AI Adoption Map, a Production Readiness Quadrant, and a 2020→2026+ Technological Evolution Timeline.

You get one self-contained daily report — as an interactive HTML web app, a Markdown file, or a live auto-updating server. **No account, no signup, no third-party dependencies.**

---

## What you get

| | |
|---|---|
| **2-Section Opening Hub** | Land on a clean dual portal (**Global Tech** and **3D, VFX & Tech**) with live signal metrics, top breakthroughs, and one-click switching. |
| **Global Tech Continuity** | Duplicate news merges into one storyline with source counts, importance scoring, 30-day memory (`NEW` vs `TRACKING · day N`), and searchable full index. |
| **3D, VFX & Tech Infographics** | Inline SVG Discipline Donut, Stacked Channel Bars, 2D Production Readiness Quadrant, Tool Velocity Chart, 7-Day Curve, and Evolution Benchmark Bars. |
| **Role-Tailored Studio Briefs** | Filter insights by **Artists**, **VFX & CG Supervisors**, or **Technical Heads**, plus inspect the interactive 7-stage VFX Pipeline AI Adoption Map. |
| **2020 → 2026+ Evolution Tracker** | Trace how NeRFs, 3DGS, ControlNet, SAM 2, generative video, and interactive 3D world models evolved into studio production. |
| **Zero Dependencies · English** | Pure Python 3.9+ standard library and self-contained inline SVG/HTML/JS; all reports and logs are English. |

---

## Try it in 3 commands

You need **Python 3.9+**. Nothing to install.

```bash
git clone https://github.com/vickytronz/AiSync2030.git
cd AiSync2030
python3 -m aisync2030 run
```

Open the generated dual-stream report:

```
reports/<today>/BOT_RADAR_Daily_<today>.html
```

Two other useful commands:

```bash
python3 -m aisync2030 doctor     # check which Global & 3D/VFX sources are reachable
python3 -m aisync2030 sources    # inspect the full Global Tech & 3D/VFX source registry
```

---

## Or open the live app

If you'd rather **just open a tab and see today's updates**, run:

```bash
./start_app.sh                  # then open http://localhost:8000
```

The app refreshes itself when you open it, every 30 minutes while open, and whenever you click **Refresh now** in the top bar. If a refresh fails, the last good report stays readable.

---

## Where things are

```
README.md              ← overview (you are here)
docs/TECHNICAL.md      ← full guide: architecture, scoring, VFX pipeline, options
docs/index.html        ← product / landing page
docs/screenshot.png    ← dashboard preview

aisync2030/config.py   ← Global & 3D/VFX sources, taxonomy, entities, radar & evolution tables
aisync2030/vfx_report.py ← 3D, VFX & Tech SVG infographics, pipeline map & studio UI
aisync2030/report.py   ← BOT RADAR opening hub, Global Tech view & Markdown output
state/vfx_briefs.json  ← curated technical dossiers (3DGS, CopyCat, Gen-Video, Mocap, OpenUSD)
state/editorial_*.json ← optional hand-written Global deep-research briefs

app.py                 ← web app entry point
start_app.sh           ← one-command launcher
run_daily.sh           ← daily scheduled run
```

---

## Good to know

- Summaries come from public headlines and are **not individually fact-checked** — open the original article before citing anything.
- Analytical assessments and Artist/Supervisor/Tech Head guidance are rule-driven studio synthesis, not investment or legal advice.
- Multi-year Evolution Benchmarks (2020 → 2026+) are curated studio reference baselines labeled alongside live collected signals.
- Cross-day memory (`state/history.json`) tracks Global Tech and 3D, VFX & Tech continuity independently across rolling 30-day windows.

---

## Automate it

`.github/workflows/daily.yml` rebuilds and deploys the live app at **https://vickytronz.github.io/AiSync2030/** every **2 hours** (with rolling 30-day memory cached across runs) and attaches an archival report bundle as an artifact. No secrets required. You can also run `./start_app.sh` locally or schedule cron via `deploy/crontab.example`.

---

## Contributing & license

See [CONTRIBUTING.md](CONTRIBUTING.md). Keep it dependency-free, keep outputs English, and never commit generated reports or credentials.

[MIT](LICENSE) © 2026 vickytronz / BOT RADAR contributors.
