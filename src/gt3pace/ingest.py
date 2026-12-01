"""Ingest stage: read raw Al Kamel CSVs from data/raw/ into data/interim/."""
#1. Imports
import pandas as pd
from gt3pace.config import load_config

# 2. The function
def read_timecard(path) -> pd.DataFrame:
    """Read the raw Time Cards CSV exactly as written (all columns as text)."""
    df = pd.read_csv(path, sep=";", encoding="utf-8-sig", dtype=str)
    # raw copy only: quirks (padded names, empty column) fixed in clean
    return df

# 3. Get the raw csv value into python as a table
# and run the function defined in 2.
if __name__=="__main__":
    cfg = load_config()
    in_path = cfg["paths"]["raw"] / cfg["files"]["timecards"]
    laps = read_timecard(in_path)
    out_path = cfg["paths"]["interim"] / cfg["files"]["laps"]
    out_path.parent.mkdir(parents=True, exist_ok=True)
    laps.to_parquet(out_path,index=False)
    print(f"Saved {laps.shape[0]} rows to {out_path}") 
    
