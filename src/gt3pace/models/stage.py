"""Models stage entry point: read the features panel and keep clean laps (no models yet)."""
import pandas as pd
from gt3pace.config import load_config


def keep_clean_laps(df: pd.DataFrame) -> pd.DataFrame:
    """Keep only clean laps (IS_CLEAN is True): no FCY, in-lap, out-lap or restart. All columns and the row order are kept."""
    return df[df["IS_CLEAN"]].copy()


def run(cfg: dict) -> None:
    """Read features parquet, keep clean laps, print the row count before and after."""
    in_path = cfg["paths"]["processed"] / cfg["files"]["features"]
    laps = pd.read_parquet(in_path)
    print(f"Read {laps.shape[0]} rows from {in_path}")
    clean_laps = keep_clean_laps(laps)
    print(f"Kept {clean_laps.shape[0]} clean laps of {laps.shape[0]}")


if __name__ == "__main__":
    cfg = load_config()
    run(cfg)
