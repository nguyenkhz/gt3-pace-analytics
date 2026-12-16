"""Models stage entry point: read the features panel (no models yet)."""
import pandas as pd
from gt3pace.config import load_config


def run(cfg: dict) -> None:
    """Read features parquet and print its row count."""
    in_path = cfg["paths"]["processed"] / cfg["files"]["features"]
    laps = pd.read_parquet(in_path)
    print(f"Read {laps.shape[0]} rows from {in_path}")


if __name__ == "__main__":
    cfg = load_config()
    run(cfg)
