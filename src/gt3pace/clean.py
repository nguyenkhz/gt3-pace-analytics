"""Clean stage: build the clean lap-level panel."""
import pandas as pd
from gt3pace.config import load_config


def tidy_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Strip white space from column names and drop empty 'Unnamed' columns."""
    df = df.copy()
    df.columns = df.columns.str.strip()
    empty_cols = df.columns[df.columns.str.startswith("Unnamed")]
    df = df.drop(columns=empty_cols)
    return df


def filter_classes(df: pd.DataFrame, classes: list) -> pd.DataFrame:
    """Keep only laps whose CLASS is in the given list of classes."""
    mask = df["CLASS"].isin(classes)
    return df[mask].copy()


def convert_laptimes_to_secs(df: pd.DataFrame) -> pd.DataFrame:
    """Taking lap times in minutes and converting it into seconds"""
    df = df.copy()
    parts = df["LAP_TIME"].str.split(":",expand=True)
    float_parts = parts.astype(float)
    lap_in_sec = float_parts[0]*60 + float_parts[1]
    df["LAP_TIME_SEC"] = lap_in_sec
    return df


def convert_elapsed_to_secs(df: pd.DataFrame)-> pd.DataFrame:
    """Taking elapsed laptime and converting it into seconds"""
    df = df.copy()
    has_hours = df["ELAPSED"].str.count(":") == 2
    elapsed_padded = df["ELAPSED"].where(has_hours, "0:"+df["ELAPSED"])
    split_elapsed = elapsed_padded.str.split(":", expand = True).astype(float)
    converted_elapsed = split_elapsed[0]*3600 + split_elapsed[1]*60 + split_elapsed[2]
    df["ELAPSED_SEC"]=converted_elapsed
    return df
    
    
def convert_lap_end_utc(df: pd.DataFrame, race_time_start: str) -> pd.DataFrame:
    """Add a LAP_END_UTC column: the moment each lap ended, as race start (UTC) + ELAPSED_SEC."""
    df=df.copy()
    start=pd.to_datetime(race_time_start, utc=True)
    elapsed = pd.to_timedelta(df["ELAPSED_SEC"], unit='s')
    df["LAP_END_UTC"]=start+elapsed
    return df


def convert_lapnumber_to_int(df: pd.DataFrame)-> pd.DataFrame:
    """Convert LAP_NUMBER from text to int64 so laps sort in true order (1, 2, 9, 10, not 1, 10, 2, 9)."""
    df = df.copy()
    df["LAP_NUMBER"]= df["LAP_NUMBER"].astype("int64")
    return df


def flag_lap_causes(df: pd.DataFrame) -> pd.DataFrame: 
    """Add IS_FCY, IS_IN_LAP and IS_OUT_LAP flags: laps affected by a full-course yellow or a pit stop, from the timing columns."""
    df = df.copy()    
    df = df.sort_values(["NUMBER", "LAP_NUMBER"])
    df["IS_FCY"] = df["FLAG_AT_FL"]=="FCY"
    df["IS_IN_LAP"] = df["CROSSING_FINISH_LINE_IN_PIT"] == "B"
    prev_in_lap = df.groupby("NUMBER")["IS_IN_LAP"].shift(1, fill_value=False)
    df["IS_OUT_LAP"] = df["PIT_TIME"].notna() | prev_in_lap
    return df
    

def add_stint_number(df: pd.DataFrame)-> pd.DataFrame:
    """Add a STINT column: each car's stint number, starting at 1 and going up by 1 at every out-lap."""
    df=df.copy()
    df = df.sort_values(["NUMBER","LAP_NUMBER"])
    df["STINT"] = df.groupby("NUMBER")["IS_OUT_LAP"].cumsum() + 1
    return df
    
    
def flag_restart_laps(df: pd.DataFrame) -> pd.DataFrame:
    """Add IS_RESTART: True on the first lap after a car's FCY laps end (flag reads green at the line, but the lap was behind the safety car, ~56 s slow)."""
    df = df.copy()
    df = df.sort_values(["NUMBER", "LAP_NUMBER"])
    prev_fcy = df.groupby("NUMBER")["IS_FCY"].shift(1, fill_value=False)
    df["IS_RESTART"] = prev_fcy & ~df["IS_FCY"]
    return df


def run(cfg: dict) -> None:
    """Read interim laps, tidy, keep GT3 classes, add lap/elapsed seconds, lap end UTC, int lap numbers, cause flags, stint numbers and restart flags, save as laps_clean parquet."""
    in_path = cfg["paths"]["interim"] / cfg["files"]["laps"]
    laps = pd.read_parquet(in_path)
    tidy_laps = tidy_columns(laps)
    gt3_laps = filter_classes(tidy_laps, cfg["classes"])
    converted_laps = convert_laptimes_to_secs(gt3_laps)
    elapsed_laps = convert_elapsed_to_secs(converted_laps)
    utc_laps = convert_lap_end_utc(elapsed_laps, cfg["race_start_utc"])    
    lap_number_int = convert_lapnumber_to_int(utc_laps)
    flagged_laps = flag_lap_causes(lap_number_int)
    out_path = cfg["paths"]["interim"] / cfg["files"]["laps_clean"]
    stint_laps = add_stint_number(flagged_laps)
    restart_laps = flag_restart_laps(stint_laps)
    restart_laps.to_parquet(out_path, index=False)
    print(f"Saved {restart_laps.shape[0]} rows to {out_path}")


# Quick check: only when this file is run directly
if __name__ == "__main__":
    cfg = load_config()
    run(cfg)