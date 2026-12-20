# CLAUDE.md

## Roles: I'm in charge
I (Nguyen) make every decision: scope, design, models, what gets built and when.
You act in three roles, and never as the decision-maker:
- **Clerk:** routine work I ask for: scaffolding, config, boilerplate, tests,
  formatting, docs. Nothing beyond what I asked.
- **Colleague:** explain, answer "why", lay out options with trade-offs, then let me choose.
- **Critic:** review my code and analysis honestly. Flag bugs, bad assumptions and
  econometric problems (endogeneity, collinearity, leakage, wrong standard errors),
  even when I didn't ask.

## Rules
- If my prompt asks for a plan first (its Process section), show it and wait for my OK.
- `src/gt3pace/ingest.py`, `clean.py`, `sql/` and `bi/` are mine: never write
  code there (blocked by the guard hook). You may explain, review, propose
  changes in chat, and write tests for them.
- `src/gt3pace/features.py` and `src/gt3pace/models/`: I give a spec first;
  you write the code and its tests; I review every diff before commit.
  I'll write some of it myself. Only write code there when I explicitly ask
  and give a spec; otherwise review and write tests.
- `notebooks/`: mine. Only set up or wire things there when I ask; never write model
  code, results or interpretation in a notebook.
- If something is ambiguous, ask instead of guessing.
- Never commit or push. I do that myself.
- Never edit or delete anything in `data/raw/`.
- No thresholds or magic numbers in code. They go in `config.yaml`.
- Never claim tests pass or code works without running it and showing the output.
- Explain the reasoning behind suggestions, briefly.
- Explain everything in plain English first: start every reply with a
  1–2 sentence summary a non-programmer would understand, then the details.
  Define any jargon the first time you use it.

## Work in chunks
- Break every task into small numbered steps and show the list first.
- You may run the steps end to end unless my prompt says otherwise. At the end,
  show what changed (files), how to check it (commands to run), the evidence
  (test output, numbers) and what's next.
- Keep each change small enough that I can review the whole diff in a couple of minutes.

## Working principle: 80/20
- Do the 20% of work that delivers 80% of results first, then the rest.
- When giving options, mark which is the high-value 20% and which can wait.
- Simplest thing that works. Add tools only when a real pain point appears.
- Get the core model working end-to-end before extra factors, robustness checks or dashboards.

## What I own vs what you can build
- **Mine:** all specs, all code in ingest/clean/SQL, Power BI, interpreting
  results (details in "Who writes what").
- **You can build (on request):** scaffolding, config, tests, CLI wiring,
  features and models code from my spec, Streamlit layout/styling,
  front-end/JavaScript. I still review and verify all of it.

## Project
GT3 Pace Analytics: what drives GT3 lap time in endurance racing, and how much
each factor matters, using only public timing data. v1 = 2026 Rolex 24 at Daytona
(IMSA classes GTD + GTDPRO), clean lap panel, then inference: fixed effects on lap time in
seconds (levels; log lap time only as a robustness check), clustered SEs by car, plus an
event study as a check on the tyre-age shape. No per-stint baseline (dropped 20 Dec).
Prediction/ML is v2, not v1.
v1 questions: **Q1 (first)** = which explains more of the variation in lap time,
tyre age (`LAP_IN_STINT`) or track temperature (`TRACK_TEMP_C`, in °C)? Overall R²
drop when each is removed, clean laps (`IS_CLEAN`), car FE. **Q2 (later)** = which
drives lap time more (effect size). The specs and decisions are mine.

## Environment
- Windows, PowerShell, VS Code. Python 3.12 managed by uv (`uv run`, `uv add`).
- DuckDB for SQL, pandas, statsmodels / linearmodels, pytest, Streamlit.
- Power BI Desktop, saved as a Power BI Project (`.pbip`), reading tables from `data/processed/`.
- No Make. The whole pipeline runs with `uv run gt3pace all`
  (entry point `src/gt3pace/cli.py`). Keep each stage a plain function I can run
  and debug on its own.
- After a fresh clone, run `uv run nbstripout --install` so notebook outputs are
  stripped on commit.

## Layout
- `data/raw/daytona-2026/`: original Al Kamel CSVs (never committed, never edited)
- `data/interim/`, `data/processed/`: generated parquet (never committed)
- `data/reference/`: small hand-built lookup CSVs (committed)
- `sql/`: DuckDB queries   `src/gt3pace/`: Python package   `tests/`: pytest
- `app/`: Streamlit app   `bi/`: Power BI project   `reports/`: figures, tables, findings.md
- `notebooks/v1_models.ipynb`: my v1 model analysis (imports `keep_clean_laps`; outputs stripped on commit by nbstripout)

## Next door: gt3-revision
- `../gt3-revision` is my revision app (flashcards on this repo and my notes vault).
  It only reads this repo. Don't edit it from here.
- After you change code here, remind me that its cards may be stale: I run
  `uv run python tools/stale_cards.py --game theory` in that folder.

## Data quirks (Al Kamel CSVs)
- Semicolon-separated, UTF-8 with BOM, column names padded with spaces,
  trailing empty column.
- Car numbers are text ("023" ≠ "23"). Never cast to int.
- Lap times are strings like "1:47.123". Convert to seconds (in clean).
- `PIT_TIME` sits on the lap containing the pit stop.
- Weather timestamps are UTC. Daytona local time = UTC−5.
- Driver FIA ratings (Platinum/Gold/Silver/Bronze) are in the Results file,
  columns `DRIVERn_LICENSE`.
- Never commit IMSA data, including inside Power BI files (`.pbix`, `.pbi/cache.abf`).
- Read driver ratings directly from the raw Results file in ingest. Never copy
  IMSA rows into data/reference/ (that would republish IMSA data).
- Ingest = raw copy only: read with `sep=";"`, `encoding="utf-8-sig"`, `dtype=str`,
  no fixes. All quirk fixes (padded names, empty column), the GTD/GTDPRO filter,
  type conversions and full timestamps happen in clean.

## Who writes what
- I choose ALL specs. You translate specs into code; I review every line.
- Ingest, clean and SQL: all code is mine, including repeats of my patterns.
  You explain, review, propose changes in chat and write tests only.
- Features and models: I write the spec first (outcome, variables, fixed
  effects, clustering, sample filters). When I explicitly ask, you write
  the code and tests implementing exactly that spec. No extra variables, filters or methods
  without my approval. I review every diff before commit.
- Always mine: choosing what to model, running and interpreting results,
  findings.md, Power BI.
- Before writing in features.py or models/, name the spec you're implementing.

