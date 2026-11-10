<div align="center">

# AiSync2030

**Your daily AI & tech briefing. Already updated when you open it.**

![Python](https://img.shields.io/badge/python-3.9%2B-blue?logo=python&logoColor=white)
![Dependencies](https://img.shields.io/badge/dependencies-0-brightgreen)
![License](https://img.shields.io/badge/license-MIT-green)

[**Open the live app**](https://ad66a5036d37fb469.apps.workbuddy.host/?sharecode=NLIU37QCOR) ·
[**Full documentation**](docs/TECHNICAL.md) ·
[**Product page**](docs/index.html)

</div>

![AiSync2030 dashboard](docs/screenshot.png)

---

## What is this?

Keeping up with AI news means reading the same story five times and still
missing *why it matters*. **AiSync2030** fixes that.

It collects the day's AI and tech headlines from hundreds of public sources,
groups duplicate coverage into **one storyline**, ranks stories by importance,
remembers what happened on previous days, and writes a clear briefing that
explains the context behind each story.

You get one report a day — as a web page, a Markdown file, or a live app that
refreshes itself. **No account, no signup, no installation, no dependencies.**

---

## What you get

| | |
|---|---|
| **One storyline, not ten headlines** | When 10 outlets cover the same launch, you see one card with 10 sources. |
| **A ranked briefing** | Importance scoring weighs source credibility, how many independent outlets confirm a story, and community signals. |
| **Context, not just summaries** | Every story says what happened, why it matters, and what could follow. Facts and opinion are kept clearly separate. |
| **Memory across days** | Stories are marked `NEW` or `TRACKING · day 3`, with links to earlier coverage. |
| **Click-to-expand flash cards** | Skim the headlines, click any card to reveal the full detail. |
| **Fully English** | All reports, logs and filenames are English. |

---

## Try it in 3 commands

You need **Python 3.9+**. Nothing to install.

```bash
git clone https://github.com/vickytronz/AiSync2030.git
cd AiSync2030
python3 -m aisync2030 run
```

That's it. Open the generated report:

```
reports/<today>/AiSync2030_Daily_<today>.html
```

Two other useful commands:

```bash
python3 -m aisync2030 doctor     # check which news sources are reachable
python3 -m aisync2030 sources    # see the full source list
```

---

## Or open the app

If you'd rather **just open a tab and see today's updates**, run:

```bash
./start_app.sh                  # then open http://localhost:8000
```

The app refreshes itself when you open it, every 30 minutes while it's open,
and whenever you click **Refresh now**. If a refresh fails, the last good report
stays readable. There's no database, no build step, and no server to configure.

---

## Where things are

```
README.md              ← you are here (the short version)
docs/TECHNICAL.md      ← the full guide: architecture, scoring, all options
docs/index.html        ← product / landing page
docs/screenshot.png    ← dashboard preview

aisync2030/config.py   ← change sources, keywords, scoring weights
aisync2030/report.py   ← change the report layout and flash cards
state/editorial_*.json ← optional hand-written deep-research briefs

app.py                 ← web app entry point
start_app.sh           ← one-command launcher
run_daily.sh           ← daily scheduled run
```

To change what the agent watches, edit `aisync2030/config.py` — all sources,
entities and weights are plain data tables. The full guide in
[docs/TECHNICAL.md](docs/TECHNICAL.md) explains everything else.

---

## Good to know

- Summaries come from public headlines and are **not individually
  fact-checked** — open the original article before citing anything.
- The "why it matters" text is automated analysis, not a quote from a source,
  and is **not investment advice**.
- On day one the memory is empty, so cross-day context improves after a few
  consecutive runs.
- News feeds occasionally rate-limit or change format; the agent logs it and
  still produces a report from the remaining sources.

---

## Automate it

`.github/workflows/daily.yml` is included. Once Actions is enabled on the repo,
it builds a fresh briefing at **06:00 UTC every day** and attaches it as a
downloadable artifact. No secrets required. You can also use cron locally —
see `deploy/crontab.example`.

---

## Contributing & license

See [CONTRIBUTING.md](CONTRIBUTING.md). In short: keep it dependency-free,
keep outputs English, don't commit generated reports or credentials.

[MIT](LICENSE) © 2026 vickytronz.

---

<div align="center">

**Open it. It's already updated.**

</div>
