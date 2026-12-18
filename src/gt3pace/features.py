"""Features stage: derive model inputs from the clean lap panel."""
import numpy as np
import pandas as pd
from gt3pace.config import load_config


def add_is_clean(df: pd.DataFrame) -> pd.DataFrame:
    """Add IS_CLEAN: True when a lap is not under full-course yellow, not an in-lap, not an out-lap and not a restart lap (the laps used in the model)."""
    df = df.copy()
    df["IS_CLEAN"] = ~df["IS_FCY"] & ~df["IS_IN_LAP"] & ~df["IS_OUT_LAP"] & ~df["IS_RESTART"]
    return df


def add_lap_in_stint(df: pd.DataFrame) -> pd.DataFrame:
    """Add LAP_IN_STINT: which lap of its stint each lap is (1, 2, 3...), restarting at every pit stop. Proxy for tyre age + fuel burn."""
    df = df.copy()
    df = df.sort_values(["NUMBER", "LAP_NUMBER"])
    df["LAP_IN_STINT"] = df.groupby(["NUMBER", "STINT"]).cumcount() + 1
    return df


def add_green_lap_in_stint(df: pd.DataFrame) -> pd.DataFrame:
    """Add GREEN_LAP_IN_STINT: running count of non-FCY laps in each car's stint (1 on the stint's first green lap; FCY laps keep the count so far, 0 before the first green lap). Like LAP_IN_STINT, without the laps behind the safety car."""
    df = df.copy()
    df = df.sort_values(["NUMBER", "LAP_NUMBER"])
    is_green = (~df["IS_FCY"]).astype("int64")
    df["GREEN_LAP_IN_STINT"] = is_green.groupby([df["NUMBER"], df["STINT"]]).cumsum()
    return df


def add_track_temp_c(df: pd.DataFrame, weather: pd.DataFrame) -> pd.DataFrame:
    """Add TRACK_TEMP_C: mean track temperature (°C) of the weather readings taken during each lap.
    Lap window = (LAP_END_UTC - LAP_TIME_SEC, LAP_END_UTC]: start excluded, end included, so a
    reading on the line between two laps counts once, for the lap that ends there.
    No reading in the window: the most recent reading before the lap ends."""
    df = df.copy()
    # readings as numbers (they arrive as text), in time order for the search below
    readings = pd.DataFrame(
        {
            "TIME_SEC": pd.to_numeric(weather["TIME_UTC_SECONDS"]),
            "TEMP_F": pd.to_numeric(weather["TRACK_TEMP"]),
        }
    ).sort_values("TIME_SEC")
    times = readings["TIME_SEC"].to_numpy()
    temps_f = readings["TEMP_F"].to_numpy()

    # lap window in Unix seconds, the same clock as TIME_UTC_SECONDS
    epoch = pd.Timestamp(0, tz="UTC")
    lap_end = (df["LAP_END_UTC"] - epoch).dt.total_seconds().to_numpy()
    lap_start = lap_end - df["LAP_TIME_SEC"].to_numpy()

    # number of readings at or before each time (side="right": a tie counts as "at or before")
    upto_end = np.searchsorted(times, lap_end, side="right")
    upto_start = np.searchsorted(times, lap_start, side="right")
    n_in_lap = upto_end - upto_start  # readings with start < time <= end

    # sum of the readings in each window = running total at end - running total at start
    running_total = np.concatenate([[0.0], np.cumsum(temps_f)])
    window_mean_f = (running_total[upto_end] - running_total[upto_start]) / np.maximum(n_in_lap, 1)

    # no reading in the window: last reading at or before the lap end (NaN if there is none)
    last_reading_f = np.where(upto_end > 0, temps_f[np.maximum(upto_end - 1, 0)], np.nan)

    temp_f = np.where(n_in_lap > 0, window_mean_f, last_reading_f)
    df["TRACK_TEMP_C"] = (temp_f - 32) * 5 / 9
    return df


def run(cfg: dict) -> None:
    """Read laps_clean and weather, add IS_CLEAN, LAP_IN_STINT, GREEN_LAP_IN_STINT and TRACK_TEMP_C, save as features parquet."""
    in_path = cfg["paths"]["interim"] / cfg["files"]["laps_clean"]
    laps = pd.read_parquet(in_path)
    weather_path = cfg["paths"]["interim"] / cfg["files"]["weather_out"]
    weather = pd.read_parquet(weather_path)
    clean_laps = add_is_clean(laps)
    stint_age_laps = add_lap_in_stint(clean_laps)
    green_age_laps = add_green_lap_in_stint(stint_age_laps)
    temp_laps = add_track_temp_c(green_age_laps, weather)
    out_path = cfg["paths"]["processed"] / cfg["files"]["features"]
    out_path.parent.mkdir(parents=True, exist_ok=True)
    temp_laps.to_parquet(out_path, index=False)
    print(f"Saved {temp_laps.shape[0]} rows to {out_path}")


if __name__ == "__main__":
    cfg = load_config()
    run(cfg)