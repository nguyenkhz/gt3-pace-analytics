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
    
    
def run(cfg: dict) -> None:
    """Read interim laps, tidy the column names, save as laps_clean parquet."""
    in_path = cfg["paths"]["interim"] / cfg["files"]["laps"]    
    laps = pd.read_parquet(in_path)
    tidy_laps = tidy_columns(laps)
    out_path = cfg["paths"]["interim"] / cfg["files"]["laps_clean"]    
    tidy_laps.to_parquet(out_path, index=False)
    print(f"Saved {tidy_laps.shape[0]} rows to {out_path}") 

# Quick check: only when this file is run directly
if __name__ == "__main__":
    cfg = load_config()
    run(cfg)
