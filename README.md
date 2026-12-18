# GT3 Pace Analytics

**What drives GT3 lap time in endurance racing, and how much does each factor matter?**

An econometrics project estimating the drivers of GT3 lap time using only public timing data, starting with the 2026 Rolex 24 at Daytona (IMSA GTD / GTD PRO). The core problem is inference with missing variables on noisy panel data: tyre changes, fuel load and telemetry are not public, so they have to be inferred.

## Factors investigated
- Tyre degradation and fuel burn (inferred from pit stop timing)
- Driver skill and FIA driver rating (Platinum / Gold / Silver / Bronze)
- Track and air temperature, day vs night, track evolution
- Traffic (GT3s ahead, prototypes lapping)
- Car model relative tyre wear after Balance of Performance
- Pit stop strategy and caution periods

## v1 research questions
- **Q1 (first):** which explains more of the variation in lap time, tyre age or track temperature? Clean laps, car fixed effects, compared by how much the overall R² drops when each factor is removed.
- **Q2 (later):** which drives lap time more (effect size)?

## Approach (v1)
- Clean lap-level panel from official IMSA timing CSVs
- Baseline: per-stint linear degradation slope (the industry-standard approach)
- Event study around pit stops: non-parametric degradation curve
- Fixed-effects model on lap time in seconds (log lap time as a robustness check and for cross-track comparison in v2), each factor estimated with standard errors clustered by car
- Findings report, Power BI dashboard and Streamlit app

## Status
- [x] Repo setup
- [ ] Ingest Daytona 2026 timing data (Time Cards and Weather done; Results file to do)
- [x] Stint and pit stop reconstruction
- [ ] Feature engineering (tyre age, fuel proxy, traffic, weather) (in progress: clean-lap flag, laps into stint, green laps into stint and track temperature per lap done)
- [ ] Models (stage wired into the pipeline; first model next)
- [ ] Baseline degradation model
- [ ] Event study and fixed-effects model
- [ ] Findings report
- [ ] Power BI dashboard
- [ ] Streamlit app

## Roadmap
- **v2:** more IMSA rounds plus WEC (incl. Le Mans) / ELMS, out-of-sample testing across tracks, mixed models and LightGBM
- **v3:** cross-series driver skill, latent tyre-change detection, race strategy simulation

## Stack
Python, DuckDB (SQL), pandas, statsmodels / linearmodels, Power BI, Streamlit, pytest, uv

## Running it
The whole pipeline runs with one command:
    uv run gt3pace all

## Data
Raw timing data comes from IMSA's and WEC's official results sites and is not included in this repo.

## How this project is built
I lead the project: the research question, identification strategy, model
specifications, data cleaning logic, dashboards and interpretation of results are mine.
I use [Claude Code](https://claude.com/claude-code) for the routine work:
scaffolding, config, boilerplate, tests, code review, and turning my specifications into code.
I review every change before it's committed.

To keep owning the code, I also keep a local revision app next to this repo
(`gt3-revision`, not part of this repo): spaced-repetition flashcards on this
pipeline and the econometrics behind it, checked against this code.

