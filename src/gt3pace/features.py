"""Features stage: derive model inputs from the clean lap panel."""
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


def run(cfg: dict) -> None:
    """Read laps_clean, add IS_CLEAN, LAP_IN_STINT and GREEN_LAP_IN_STINT, save as features parquet."""
    in_path = cfg["paths"]["interim"] / cfg["files"]["laps_clean"]
    laps = pd.read_parquet(in_path)
    clean_laps = add_is_clean(laps)
    stint_age_laps = add_lap_in_stint(clean_laps)
    green_age_laps = add_green_lap_in_stint(stint_age_laps)
    out_path = cfg["paths"]["processed"] / cfg["files"]["features"]
    out_path.parent.mkdir(parents=True, exist_ok=True)
    green_age_laps.to_parquet(out_path, index=False)
    print(f"Saved {green_age_laps.shape[0]} rows to {out_path}")


if __name__ == "__main__":
    cfg = load_config()
    run(cfg)