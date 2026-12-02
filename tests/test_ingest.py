import pandas as pd
import pytest

from gt3pace.ingest import read_timecard, run

# Tiny fake Al Kamel Time Cards file with the real quirks:
# semicolons, padded column names, trailing empty column, leading-zero car
# number, string lap times, and a blank PIT_TIME on a non-pit lap.
FAKE_TIMECARDS = (
    "NUMBER; DRIVER_NUMBER; LAP_NUMBER; LAP_TIME;PIT_TIME;\n"
    "023;2;1;2:55.481;;\n"
    "23;1;1;1:47.123;0:45.000;\n"
)


@pytest.fixture
def raw_csv(tmp_path):
    """Write the fake file the way Al Kamel does: UTF-8 with BOM."""
    path = tmp_path / "timecards.csv"
    path.write_text(FAKE_TIMECARDS, encoding="utf-8-sig")
    return path


def test_bom_is_stripped_from_first_column(raw_csv):
    df = read_timecard(raw_csv)
    assert df.columns[0] == "NUMBER"


def test_car_numbers_stay_text(raw_csv):
    df = read_timecard(raw_csv)
    assert df["NUMBER"].tolist() == ["023", "23"]


def test_lap_times_stay_strings(raw_csv):
    df = read_timecard(raw_csv)
    assert df[" LAP_TIME"].tolist() == ["2:55.481", "1:47.123"]


def test_raw_quirks_are_kept_for_clean(raw_csv):
    # Ingest is a raw copy: padded names and the empty trailing column
    # survive here and are fixed in clean. If this fails, that split changed.
    df = read_timecard(raw_csv)
    assert " LAP_NUMBER" in df.columns
    assert df.columns[-1].startswith("Unnamed")


def test_blank_space_become_nan(raw_csv):
    df = read_timecard(raw_csv)
    assert df["PIT_TIME"].isna().tolist() == [True, False] # Check for the exact pattern of missing value
    assert df["PIT_TIME"].iloc[1] == "0:45.000"


def test_run_writes_interim_parquet(raw_csv, tmp_path, capsys):
    interim = tmp_path / "interim"
    cfg = {
        "paths": {"raw": raw_csv.parent, "interim": interim},
        "files": {"timecards": raw_csv.name, "laps": "laps.parquet"},
    }
    run(cfg)

    out = pd.read_parquet(interim / "laps.parquet")
    assert len(out) == 2
    assert out["NUMBER"].tolist() == ["023", "23"]  # text survives parquet
    assert "Saved 2 rows" in capsys.readouterr().out
