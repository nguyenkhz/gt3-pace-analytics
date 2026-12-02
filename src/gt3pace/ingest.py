"""Ingest stage: read raw Al Kamel CSVs from data/raw/ into data/interim/."""
# 1. Imports
import pandas as pd
from gt3pace.config import load_config


# 2. The function
def read_timecard(path) -> pd.DataFrame:
    """Read the raw Time Cards CSV: all columns as text, blanks become NaN."""
    df = pd.read_csv(path, sep=";", encoding="utf-8-sig", dtype=str)
    # raw copy only: quirks (padded names, empty column) fixed in clean
    return df


def read_weather(path) -> pd.DataFrame:
    """Read the raw Weather CSV: all columns as text, blanks become NaN."""
    df = pd.read_csv(path, sep=";", encoding="utf-8-sig", dtype=str)
    # raw copy only: quirks (empty column, units, RAIN=-1) fixed in clean
    return df


# 3. Quick check: run on the real file and save it
def run(cfg:dict) -> None:
    """Read raw Time cards and Weather and save raw copies to interim parquet"""
    in_path = cfg["paths"]["raw"] / cfg["files"]["timecards"]
    laps = read_timecard(in_path)
    out_path = cfg["paths"]["interim"] / cfg["files"]["laps"]
    out_path.parent.mkdir(parents=True, exist_ok=True)
    laps.to_parquet(out_path, index=False)
    print(f"Saved {laps.shape[0]} rows to {out_path}")

    weather_in = cfg["paths"]["raw"] / cfg["files"]["weather"]
    weather = read_weather(weather_in)
    weather_out = cfg["paths"]["interim"] / cfg["files"]["weather_out"]
    weather.to_parquet(weather_out, index=False)
    print(f"Saved {weather.shape[0]} rows to {weather_out}")


# 4. Quick check: only when this file is run directly
if __name__ == "__main__":
    cfg = load_config()
    run(cfg)