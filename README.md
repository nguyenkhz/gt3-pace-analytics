# GT3 Pace Analytics: v1

**v1 question: at the 2026 Rolex 24 at Daytona, what explains more of the variation in GT3 lap time, tyre age or track temperature?**

An econometrics project on public IMSA timing data for the 2026 Rolex 24 at Daytona (GTD and GTD PRO). Tyre changes, fuel loads and telemetry are not public, so tyre age is inferred from pit stops and track temperature from the official weather feed.

## Research questions
- **Q1 (first):** which explains more of the variation in lap time, tyre age or track temperature? Clean laps, car fixed effects, compared by how much the overall R² drops when each factor is removed.
- **Q2 (later):** which drives lap time more (effect size)?

## Approach
- Clean lap-level panel from official IMSA timing CSVs (Time Cards and Weather)
- Fixed-effects regressions on lap time in seconds, with car fixed effects and standard errors clustered by car (log lap time as a robustness check)
- Event study around pit stops: a lap-by-lap tyre-age curve, to check the straight-line tyre-age term
- Findings report, Power BI dashboard and Streamlit app

## Status
- [x] Repo setup
- [x] Ingest Time Cards and Weather
- [x] Clean lap panel: stints, pit stops and cause flags (yellow, in-lap, out-lap, restart)
- [ ] Features (done: clean-lap flag, tyre age as laps and green laps into stint, track temperature per lap; to do: yellow-lap count)
- [ ] Q1 fixed-effects models (in progress in `notebooks/v1_models.ipynb`: 4 models done; tests and write-up next)
- [ ] Q2 effect sizes
- [ ] Event study
- [ ] Findings report
- [ ] Power BI dashboard
- [ ] Streamlit app

## Later (v2+)
- **More factors:** driver skill and FIA driver rating (Results file), traffic, car model tyre wear after Balance of Performance, pit strategy and caution periods, air temperature, day vs night, track evolution
- **v2:** more IMSA rounds plus WEC (incl. Le Mans) / ELMS, out-of-sample testing across tracks, mixed models and LightGBM
- **v3:** cross-series driver skill, latent tyre-change detection, race strategy simulation

## Stack
Python, pandas, statsmodels / linearmodels, Jupyter, Power BI, Streamlit, pytest, uv

## Running it
The whole pipeline runs with one command:
    uv run gt3pace all

The model analysis is in `notebooks/v1_models.ipynb` (open it in VS Code and select the `.venv` kernel).

## Data
Raw timing data comes from IMSA's official results site and is not included in this repo.

## How this project is built
I lead the project: the research question, identification strategy, model
specifications, data cleaning logic, dashboards and interpretation of results are mine.
I use [Claude Code](https://claude.com/claude-code) for the routine work:
scaffolding, config, boilerplate, tests, code review, and turning my specifications into code.
I review every change before it's committed.

To keep owning the code, I also keep a local revision app next to this repo
(`gt3-revision`, not part of this repo): spaced-repetition flashcards on this
pipeline and the econometrics behind it, checked against this code.

