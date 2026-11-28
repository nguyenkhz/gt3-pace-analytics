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
- Before any change touching more than one file, show the plan and wait for my OK.
- Never write code in `src/gt3pace/ingest.py`, `clean.py`, `features.py`, `sql/` or
  `src/gt3pace/models/`. There, only explain, review and write tests.
- If something is ambiguous, ask instead of guessing.
- Never commit or push. I do that myself.
- Never edit or delete anything in `data/raw/`.
- No thresholds or magic numbers in code. They go in `config.yaml`.
- Keep explanations short. I'm learning, so explain *why*, not just *what*.

## Project
GT3 Pace Analytics: what drives GT3 lap time in endurance racing, and how much
each factor matters, using only public timing data. v1 = 2026 Rolex 24 at Daytona
(IMSA classes GTD + GTDPRO), clean lap panel, then inference (event study, log lap
time fixed effects, clustered SEs by car). Prediction/ML is v2, not v1.

## Environment
Windows, PowerShell, VS Code. Python 3.12 managed by uv (`uv run`, `uv add`).
DuckDB for SQL, pandas, statsmodels / linearmodels, pytest, Streamlit.

## Layout
- `data/raw/daytona-2026/`: original Al Kamel CSVs (never committed, never edited)
- `data/interim/`, `data/processed/`: generated parquet (never committed)
- `data/reference/`: small hand-built lookup CSVs (committed)
- `sql/`: DuckDB queries   `src/gt3pace/`: Python package   `tests/`: pytest
- `app/`: Streamlit dashboard   `reports/`: figures, tables, findings.md

## Data quirks (Al Kamel CSVs)
- Semicolon-separated, UTF-8 with BOM, column names padded with spaces,
  trailing empty column.
- Car numbers are text ("023" ≠ "23"). Never cast to int.
- Lap times are strings like "1:47.123". Convert to seconds.
- `PIT_TIME` sits on the lap containing the pit stop.
- Weather timestamps are UTC. Daytona local time = UTC−5.
