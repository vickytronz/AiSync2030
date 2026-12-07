<div align="center">

# BOT RADAR (v1.2)

**Realtime Global Tech & 3D, VFX & Tech AI Intelligence — Technical Guide.**

![Version](https://img.shields.io/badge/version-v1.2-0ea5e9)
![Python](https://img.shields.io/badge/python-3.9%2B-blue?logo=python&logoColor=white)
![Dependencies](https://img.shields.io/badge/dependencies-0-brightgreen)
![License](https://img.shields.io/badge/license-MIT-green)

[**Open the live app**](https://vickytronz.github.io/AiSync2030/) ·
[**Product page**](https://vickytronz.github.io/AiSync2030/about.html) ·
[**Report a problem**](https://github.com/vickytronz/AiSync2030/issues)

</div>

---

**BOT RADAR** (evolved from AiSync2030, keeping full `aisync2030` module and CLI compatibility) is a zero-dependency, self-updating dual-stream intelligence platform. It collects public AI, graphics, and VFX engineering signals across live feeds, deduplicates and clusters coverage into storylines, maintains separate 30-day rolling memory for Global Tech and studio VFX pipelines, and renders both a Markdown archive and an interactive HTML dashboard with inline SVG analytics.

---

## Architecture Overview

1. **Opening Portal Hub (`#home`)**:
   - Presents two equal-weight sections on launch: **Global Tech** and **3D, VFX & Tech**.
   - Surfaces live signal counts, lead headlines/breakthroughs, mini discipline heat bars, and quick-jump buttons directly into deep views.
   - Sticky top navigation (`Overview` · `Global Tech` · `3D, VFX & Tech`) plus docked live refresh badge (`#radar-live-anchor`) ensure seamless switching anywhere.

2. **Global Tech Stream (`#global`)**:
   - Retains the full Global AI & Tech collection, scoring, cross-day continuity, click-to-expand flash cards, Deep Research Briefs, Domain Landscape, Research Frontier (arXiv), Community Pulse (HN), Trend Signals, Watchlist/Risks, and Full Item Index.

3. **3D, VFX & Tech Stream (`#vfx`)**:
   - **Targeted Studio Collection (`VFX_DEFAULT_HOURS = 168`)**: 19 live-verified CG/VFX/film/GPU RSS feeds (`fxguide`, `befores & afters`, `VFX Voice`, `ACM SIGGRAPH Blog`, `ComfyUI Blog`, `Blender`, `80 Level`, `Cartoon Brew`, `AWN`, `ProVideo Coalition`, `CineD`, `NVIDIA Technical Blog`, `Unity`, `Godot`, `Reallusion`, `postPerspective`, `CGPress`), 8 specialized Google News queries, 10 Hacker News queries, `arXiv cs.GR` + targeted `cs.CV` papers, plus automatic frontier-lab crossovers from Global Tech.
   - **Strict Relevance & Anti-Noise Filtering**: Eliminates non-CG matches (aviation runways, medical CT/radiology, sports, SEO listicles, autonomous-driving LiDAR noise) before scoring.
   - **6 Studio Disciplines**:
     - `3D & Neural Geometry`
     - `VFX, Simulation & Neural Render`
     - `Animation, Rigging & Digital Humans`
     - `Generative Video, Image & World Models`
     - `Compositing, Roto, Cleanup & Color`
     - `Pipeline, DCCs & Real-Time Tech`
   - **Role Lens & Interactive Infographics (`aisync2030/vfx_report.py`)**:
     - **Role Switcher**: Highlight insights specifically for **Artists**, **VFX & CG Supervisors**, or **Technical Heads**.
     - **Discipline Donut & Stacked Channel Bars**: Industry Press vs News vs arXiv Research vs Community HN ratios.
     - **Production Readiness Quadrant**: Interactive 2D scatter plot (`Pipeline Maturity × Studio Impact`) with live-signal pulse halos and click-to-inspect capability cards.
     - **Tool & Lab Velocity + 7-Day Curve**: Tracks momentum across Nuke, Houdini, Blender, Unreal Engine, NVIDIA, ComfyUI, FLUX, Runway, Sora, Veo, Kling, 3DGS, and OpenUSD.
     - **7-Stage Studio Pipeline AI Adoption Map**: Interactive SVG pipeline (`Previs` → `3D Assets` → `Anim/Rig` → `FX/Sim` → `Lighting/Render` → `Comp/Cleanup` → `Pipeline & DI`) with `ADOPT NOW` / `PILOT` / `WATCH` badges, bottlenecks, live stories, and role advice.
     - **Evolution Timeline (2020 → 2026+) & Reference Benchmarks**: 5-wave technological progression paired with wave-5 live breakthroughs and visual benchmark bars.
     - **Deep Technical Dossiers (`state/vfx_briefs.json`)**: Actionable playbooks covering 3DGS/4DGS, CopyCat/SAM 2 compositing, generative video vs final pixel shots, markerless mocap/Audio2Face, generative 3D topology/PBR, and OpenUSD/C2PA/TPN governance.

---

## Quick Start & Commands

```bash
git clone https://github.com/vickytronz/AiSync2030.git
cd AiSync2030

python3 -m aisync2030 doctor              # probe Global & 3D/VFX connectivity
python3 -m aisync2030 sources             # print full source registries
python3 -m aisync2030 run --hours 30      # run dual pipeline (Global 30h, VFX 168h)
./start_app.sh                            # start auto-updating web server on :8000
```

If installed via `pip install .`, both `botradar` and `aisync2030` CLI commands are available.

### Output Artifacts (`reports/<date>/`)

| File | Purpose |
|---|---|
| `BOT_RADAR_Daily_<date>.html` | Interactive dual-view dashboard (Opening Hub, Global Tech, 3D/VFX/Tech + SVGs) |
| `BOT_RADAR_Daily_<date>.md` | Full archival Markdown briefing covering both streams |
| `analysis.json` | Structured summary JSON for both Global Tech and 3D, VFX & Tech |
| `raw_items.json` | Enriched Global Tech items (supports `--offline-from` re-rendering) |
| `vfx_raw_items.json` | Enriched 3D, VFX & Tech items (used automatically alongside `--offline-from`) |

---

## Repository Layout

```
AiSync2030/
├── README.md                       project overview
├── CONTRIBUTING.md                 contributor guide
├── pyproject.toml                  package metadata (`botradar` & `aisync2030` CLIs)
├── .github/workflows/daily.yml     scheduled daily BOT RADAR briefing
├── docs/
│   ├── index.html                  standalone product page
│   ├── TECHNICAL.md                this technical guide
│   └── screenshot.png              dashboard preview
├── app.py / start_app.sh           web app launcher (port 8000)
├── run_daily.sh                    scheduled daily CLI wrapper
├── aisync2030/
│   ├── config.py                   Global + 3D/VFX sources, entities, radar & evolution data
│   ├── model.py                    unified Item dataclass
│   ├── collectors.py               concurrent Global + 3D/VFX multi-channel collectors
│   ├── context.py                  relevance gates, dedupe, clustering, separate 30d memories
│   ├── analyst.py                  Global + Studio role-tailored analysis engine
│   ├── vfx_report.py               inline SVG charts, pipeline map & 3D/VFX HTML/MD renderer
│   ├── report.py                   Opening Hub, Global Tech view, router & file writer
│   ├── agent.py                    concurrent dual-stream orchestrator
│   ├── app.py                      auto-updating HTTP app & docked live status bar
│   └── __main__.py                 CLI entry point
└── state/
    ├── vfx_briefs.json             curated 3D/VFX/Tech studio dossiers
    ├── editorial_2026-11-06.json   example Global deep-research injection
    └── history.json                separate 30-day rolling memories (gitignored)
```

---

## Limitations

- Public RSS/APIs occasionally rate-limit or alter feeds; failed channels are logged and the pipeline degrades gracefully.
- Automated headlines and summaries should be verified at their original source links before citation.
- Multi-year Evolution Benchmarks (2020 → 2026+) are curated studio reference baselines rather than live-scraped metrics.

[MIT](LICENSE) © 2026 vickytronz / BOT RADAR contributors.
