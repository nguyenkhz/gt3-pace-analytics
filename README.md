# GT3 Pace Analytics

**What drives GT3 lap time in endurance racing, and how much does each factor matter?**

An econometrics project estimating the drivers of GT3 lap time using only public timing data, starting with the 2026 Rolex 24 at Daytona (IMSA GTD / GTD PRO). The core problem is inference with missing variables on noisy panel data: tyre changes, fuel load and telemetry are not public, so they have to be inferred from IMSA's datasets.

## Factors investigated
- Tyre degradation and fuel burn (inferred from pit stop timing)
- Driver skill and FIA driver rating (Platinum / Gold / Silver / Bronze)
- Track and air temperature, day vs night, track evolution
- Traffic (GT3s ahead, prototypes lapping)
- Car model relative tyre wear after Balance of Performance
- Pit stop strategy and caution periods

## Approach (v1)
- Clean lap-level panel from official IMSA timing CSVs
- Log lap time fixed-effects model, each factor estimated with uncertainty
- Compared against a standard per-stint linear degradation baseline
- Findings report and Streamlit dashboard

## Status
- [ ] Ingest Daytona 2026 timing data
- [ ] Stint and pit stop reconstruction
- [ ] Feature engineering (tyre age, fuel proxy, traffic, weather)
- [ ] Baseline degradation model
- [ ] Fixed-effects model and findings
- [ ] Dashboard

## Roadmap
- **v2:** more IMSA rounds plus WEC (incl. Le Mans) / ELMS, out-of-sample testing across tracks, mixed models and LightGBM
- **v3:** cross-series driver skill, latent tyre-change detection, race strategy simulation

## Stack
Python, DuckDB (SQL), pandas, statsmodels / linearmodels, Streamlit, pytest, uv

## How this project is built
I lead the project: research question, identification strategy, model design,
data cleaning logic and interpretation of results are mine.
[Claude Code](https://claude.com/claude-code) is used as an AI coding assistant
for low-level work: project scaffolding, config, boilerplate, tests and code review.
Every change is reviewed and committed by me.

## Data
Raw timing data comes from IMSA's and WEC's official results sites and is not included in this repo.