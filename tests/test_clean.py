import pandas as pd
import pytest

from gt3pace.clean import run, tidy_columns


@pytest.fixture
def raw_laps():
    """Small fake interim laps table, shaped like ingest's raw copy:
    padded column names, trailing empty 'Unnamed' column, all values text."""
    return pd.DataFrame(
        {
            "NUMBER": ["023", "23"],
            " LAP_NUMBER": ["1", "1"],
            " LAP_TIME": ["2:55.481", "1:47.123"],
            "PIT_TIME": [None, "0:45.000"],
            "Unnamed: 4": [None, None],
        }
    )


def test_tidy_strips_padded_names(raw_laps):
    df = tidy_columns(raw_laps)
    assert "LAP_NUMBER" in df.columns
    assert "LAP_TIME" in df.columns
    assert not any(c != c.strip() for c in df.columns)


def test_tidy_drops_unnamed_column(raw_laps):
    df = tidy_columns(raw_laps)
    assert not any(c.startswith("Unnamed") for c in df.columns)
    assert list(df.columns) == ["NUMBER", "LAP_NUMBER", "LAP_TIME", "PIT_TIME"]


def test_tidy_keeps_data_unchanged(raw_laps):
    # Only column names change; values (car numbers as text, lap time
    # strings, missing PIT_TIME) are converted later, not here.
    df = tidy_columns(raw_laps)
    assert len(df) == 2
    assert df["NUMBER"].tolist() == ["023", "23"]
    assert df["LAP_TIME"].tolist() == ["2:55.481", "1:47.123"]
    assert df["PIT_TIME"].isna().tolist() == [True, False]


def test_tidy_does_not_modify_input(raw_laps):
    # Expected to FAIL until tidy_columns stops renaming the caller's table.
    before = list(raw_laps.columns)
    tidy_columns(raw_laps)
    assert list(raw_laps.columns) == before


def test_run_writes_laps_clean(raw_laps, tmp_path, capsys):
    interim = tmp_path / "interim"
    interim.mkdir()
    raw_laps.to_parquet(interim / "laps.parquet", index=False)
    cfg = {
        "paths": {"interim": interim},
        "files": {"laps": "laps.parquet", "laps_clean": "laps_clean.parquet"},
    }
    run(cfg)

    out = pd.read_parquet(interim / "laps_clean.parquet")
    assert list(out.columns) == ["NUMBER", "LAP_NUMBER", "LAP_TIME", "PIT_TIME"]
    assert out["NUMBER"].tolist() == ["023", "23"]  # text survives parquet
    assert "Saved 2 rows" in capsys.readouterr().out
