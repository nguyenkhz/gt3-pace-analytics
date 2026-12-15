"""Features stage: derive model inputs from the clean lap panel."""
import pandas as pd
from gt3pace.config import load_config


def add_is_clean(df: pd.DataFrame) -> pd.DataFrame:
    """Add IS_CLEAN: True when a lap is not under full-course yellow, not an in-lap, not an out-lap and not a restart lap (the laps used in the model)."""
    df = df.copy()
    df["IS_CLEAN"] = ~df["IS_FCY"] & ~df["IS_IN_LAP"] & ~df["IS_OUT_LAP"] & ~df["IS_RESTART"]
    return df


def run(cfg: dict) -> None:
    """Read laps_clean, add IS_CLEAN, save as features parquet."""
    in_path = cfg["paths"]["interim"] / cfg["files"]["laps_clean"]
    laps = pd.read_parquet(in_path)
    clean_laps = add_is_clean(laps)
    out_path = cfg["paths"]["processed"] / cfg["files"]["features"]
    out_path.parent.mkdir(parents=True, exist_ok=True)
    clean_laps.to_parquet(out_path, index=False)
    print(f"Saved {clean_laps.shape[0]} rows to {out_path}")


if __name__ == "__main__":
    cfg = load_config()
    run(cfg)