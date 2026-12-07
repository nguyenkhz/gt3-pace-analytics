import pandas as pd
import pytest

from gt3pace.clean import (
    convert_elapsed_to_secs,
    convert_laptimes_to_secs,
    filter_classes,
    run,
    tidy_columns,
)


@pytest.fixture
def raw_laps():
    """Small fake interim laps table, shaped like ingest's raw copy:
    padded column names, trailing empty 'Unnamed' column, all values text.
    CLASS is padded here so run must tidy names before filtering on it;
    the GTP row is the one the class filter should drop."""
    return pd.DataFrame(
        {
            "NUMBER": ["023", "23", "7"],
            " LAP_NUMBER": ["1", "1", "1"],
            " LAP_TIME": ["2:55.481", "1:47.123", "1:35.000"],
            " ELAPSED": ["2:55.481", "10:31:38.037", "24:03:04.694"],
            "PIT_TIME": [None, "0:45.000", None],
            " CLASS": ["GTD", "GTDPRO", "GTP"],
            "Unnamed: 6": [None, None, None],
        }
    )


def test_tidy_strips_padded_names(raw_laps):
    df = tidy_columns(raw_laps)
    assert "LAP_NUMBER" in df.columns
    assert "LAP_TIME" in df.columns
    assert "CLASS" in df.columns
    assert "ELAPSED" in df.columns
    assert not any(c != c.strip() for c in df.columns)


def test_tidy_drops_unnamed_column(raw_laps):
    df = tidy_columns(raw_laps)
    assert not any(c.startswith("Unnamed") for c in df.columns)
    assert list(df.columns) == [
        "NUMBER", "LAP_NUMBER", "LAP_TIME", "ELAPSED", "PIT_TIME", "CLASS"
    ]


def test_tidy_keeps_data_unchanged(raw_laps):
    # Only column names change; values (car numbers as text, lap time
    # strings, missing PIT_TIME) are converted later, not here.
    df = tidy_columns(raw_laps)
    assert len(df) == 3
    assert df["NUMBER"].tolist() == ["023", "23", "7"]
    assert df["LAP_TIME"].tolist() == ["2:55.481", "1:47.123", "1:35.000"]
    assert df["PIT_TIME"].isna().tolist() == [True, False, True]


def test_tidy_does_not_modify_input(raw_laps):
    # Guards the df.copy() fix: renaming must not leak into the caller's table.
    before = list(raw_laps.columns)
    tidy_columns(raw_laps)
    assert list(raw_laps.columns) == before


@pytest.fixture
def tidy_laps():
    """Already-tidy table, so filter_classes is tested on its own."""
    return pd.DataFrame(
        {
            "NUMBER": ["023", "23", "7"],
            "CLASS": ["GTD", "GTDPRO", "GTP"],
        }
    )


def test_filter_keeps_listed_classes(tidy_laps):
    df = filter_classes(tidy_laps, ["GTD", "GTDPRO"])
    assert df["CLASS"].tolist() == ["GTD", "GTDPRO"]
    assert df["NUMBER"].tolist() == ["023", "23"]


def test_filter_drops_other_classes(tidy_laps):
    df = filter_classes(tidy_laps, ["GTD", "GTDPRO"])
    assert "GTP" not in df["CLASS"].tolist()
    assert len(df) == 2


def test_filter_does_not_modify_input(tidy_laps):
    filter_classes(tidy_laps, ["GTD", "GTDPRO"])
    assert len(tidy_laps) == 3
    assert tidy_laps["CLASS"].tolist() == ["GTD", "GTDPRO", "GTP"]


@pytest.fixture
def lap_times():
    """Already-tidy table, so convert_laptimes_to_secs is tested on its own."""
    return pd.DataFrame({"LAP_TIME": ["2:55.481", "1:47.123", "1:35.000"]})


def test_convert_gives_correct_seconds(lap_times):
    df = convert_laptimes_to_secs(lap_times)
    # approx: decimals in binary may differ in the last digits
    assert df["LAP_TIME_SEC"].tolist() == pytest.approx([175.481, 107.123, 95.0])


def test_convert_keeps_lap_time_text(lap_times):
    df = convert_laptimes_to_secs(lap_times)
    assert df["LAP_TIME"].tolist() == ["2:55.481", "1:47.123", "1:35.000"]


def test_convert_new_column_is_float(lap_times):
    df = convert_laptimes_to_secs(lap_times)
    assert df["LAP_TIME_SEC"].dtype == "float64"


def test_convert_does_not_modify_input(lap_times):
    convert_laptimes_to_secs(lap_times)
    assert list(lap_times.columns) == ["LAP_TIME"]


@pytest.fixture
def elapsed_times():
    """Already-tidy table, so convert_elapsed_to_secs is tested on its own.
    Covers both formats: M:SS (first race hour) and H:MM:SS, including the
    last M:SS value before the switch and hour 24 at the finish."""
    return pd.DataFrame(
        {"ELAPSED": ["2:29.028", "59:57.742", "10:31:38.037", "24:03:04.694"]}
    )


def test_elapsed_gives_correct_seconds(elapsed_times):
    df = convert_elapsed_to_secs(elapsed_times)
    # approx: decimals in binary may differ in the last digits
    assert df["ELAPSED_SEC"].tolist() == pytest.approx(
        [149.028, 3597.742, 37898.037, 86584.694]
    )


def test_elapsed_keeps_elapsed_text(elapsed_times):
    df = convert_elapsed_to_secs(elapsed_times)
    assert df["ELAPSED"].tolist() == [
        "2:29.028", "59:57.742", "10:31:38.037", "24:03:04.694"
    ]


def test_elapsed_new_column_is_float(elapsed_times):
    df = convert_elapsed_to_secs(elapsed_times)
    assert df["ELAPSED_SEC"].dtype == "float64"


def test_elapsed_does_not_modify_input(elapsed_times):
    convert_elapsed_to_secs(elapsed_times)
    assert list(elapsed_times.columns) == ["ELAPSED"]


def test_run_writes_laps_clean(raw_laps, tmp_path, capsys):
    interim = tmp_path / "interim"
    interim.mkdir()
    raw_laps.to_parquet(interim / "laps.parquet", index=False)
    cfg = {
        "paths": {"interim": interim},
        "files": {"laps": "laps.parquet", "laps_clean": "laps_clean.parquet"},
        "classes": ["GTD", "GTDPRO"],
    }
    run(cfg)

    out = pd.read_parquet(interim / "laps_clean.parquet")
    assert list(out.columns) == [
        "NUMBER", "LAP_NUMBER", "LAP_TIME", "ELAPSED", "PIT_TIME", "CLASS",
        "LAP_TIME_SEC", "ELAPSED_SEC",
    ]
    assert out["CLASS"].tolist() == ["GTD", "GTDPRO"]  # GTP row dropped
    assert "GTP" not in out["CLASS"].tolist()
    assert out["NUMBER"].tolist() == ["023", "23"]  # text survives parquet
    # approx: decimals in binary may differ in the last digits
    assert out["LAP_TIME_SEC"].tolist() == pytest.approx([175.481, 107.123])
    # one M:SS and one H:MM:SS value survive the class filter
    assert out["ELAPSED_SEC"].tolist() == pytest.approx([175.481, 37898.037])
    assert "Saved 2 rows" in capsys.readouterr().out
