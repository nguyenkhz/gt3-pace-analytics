import pandas as pd
import pytest

from gt3pace import clean  # module import: flag_restart_laps is looked up at call time
from gt3pace.clean import (
    add_stint_number,
    convert_elapsed_to_secs,
    convert_lap_end_utc,
    convert_lapnumber_to_int,
    convert_laptimes_to_secs,
    filter_classes,
    flag_lap_causes,
    run,
    tidy_columns,
)
from gt3pace.config import load_config
from gt3pace.ingest import read_timecard


@pytest.fixture
def raw_laps():
    """Small fake interim laps table, shaped like ingest's raw copy:
    padded column names, trailing empty 'Unnamed' column, all values text.
    CLASS is padded here so run must tidy names before filtering on it;
    the GTP row is the one the class filter should drop.
    Padding follows the real header: CROSSING_... padded, FLAG_AT_FL not.
    Row 023 is an in-lap under yellow; row 23 is a green out-lap."""
    return pd.DataFrame(
        {
            "NUMBER": ["023", "23", "7"],
            " LAP_NUMBER": ["1", "1", "1"],
            " LAP_TIME": ["2:55.481", "1:47.123", "1:35.000"],
            " CROSSING_FINISH_LINE_IN_PIT": ["B", None, None],
            " ELAPSED": ["2:55.481", "10:31:38.037", "24:03:04.694"],
            "PIT_TIME": [None, "0:45.000", None],
            " CLASS": ["GTD", "GTDPRO", "GTP"],
            "FLAG_AT_FL": ["FCY", "GF", "GF"],
            "Unnamed: 8": [None, None, None],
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
        "NUMBER", "LAP_NUMBER", "LAP_TIME", "CROSSING_FINISH_LINE_IN_PIT",
        "ELAPSED", "PIT_TIME", "CLASS", "FLAG_AT_FL",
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


# Written here, not read from config.yaml, so these tests check the
# function alone; the config value is checked by the typo-guard test.
TEST_RACE_START = "2026-01-24 18:40:27.399"


@pytest.fixture
def elapsed_secs():
    """Already-converted ELAPSED_SEC: first lap, after the UTC date
    change, and the finish (hour 24)."""
    return pd.DataFrame({"ELAPSED_SEC": [175.481, 37898.037, 86584.694]})


def test_lap_end_gives_correct_utc(elapsed_secs):
    df = convert_lap_end_utc(elapsed_secs, TEST_RACE_START)
    expected = pd.to_datetime(
        [
            "2026-01-24 18:43:22.880",  # short: same day as the start
            "2026-01-25 05:12:05.436",  # long: rolls over to the next day
            "2026-01-25 18:43:32.093",  # finish
        ],
        utc=True,
    )
    gap = (df["LAP_END_UTC"] - expected).abs()
    assert (gap <= pd.Timedelta("1ms")).all()  # float seconds, ~1 ms tolerance


def test_lap_end_is_utc_aware(elapsed_secs):
    df = convert_lap_end_utc(elapsed_secs, TEST_RACE_START)
    assert str(df["LAP_END_UTC"].dtype) == "datetime64[ns, UTC]"


def test_lap_end_does_not_modify_input(elapsed_secs):
    convert_lap_end_utc(elapsed_secs, TEST_RACE_START)
    assert list(elapsed_secs.columns) == ["ELAPSED_SEC"]


def test_race_start_matches_raw_hour():
    """Typo guard for config.yaml: race start + ELAPSED, shown in local time,
    must have the same clock time as the raw HOUR column. Reads the raw file
    (never committed), so it is skipped on a fresh clone without data/raw/."""
    cfg = load_config()
    raw_path = cfg["paths"]["raw"] / cfg["files"]["timecards"]
    if not raw_path.exists():
        pytest.skip(f"raw Time Cards not found: {raw_path}")

    laps = tidy_columns(read_timecard(raw_path))[["ELAPSED", "HOUR"]]
    laps = convert_elapsed_to_secs(laps).sort_values("ELAPSED_SEC")
    # a few rows across the race: first lap, mid-race (after local midnight), finish
    n = len(laps)
    sample = laps.iloc[[0, n // 2, n - 1]]

    df = convert_lap_end_utc(sample, cfg["race_start_utc"])
    local = df["LAP_END_UTC"].dt.tz_convert(cfg["local_timezone"])
    clock = local - local.dt.normalize()  # time since local midnight
    hour = pd.to_timedelta(df["HOUR"])
    gap = (clock - hour).abs()
    assert (gap <= pd.Timedelta("1ms")).all(), df.assign(LOCAL=local, GAP=gap)


@pytest.fixture
def lap_numbers():
    """Already-tidy table, so convert_lapnumber_to_int is tested on its own.
    Lap numbers are scrambled: as text they would sort "1", "10", "2", "9"."""
    return pd.DataFrame(
        {
            "NUMBER": ["023", "7", "023", "7"],
            "LAP_NUMBER": ["10", "2", "9", "1"],
        }
    )


def test_lapnumber_is_int64(lap_numbers):
    df = convert_lapnumber_to_int(lap_numbers)
    assert df["LAP_NUMBER"].dtype == "int64"


def test_lapnumber_sorts_numerically(lap_numbers):
    df = convert_lapnumber_to_int(lap_numbers)
    assert df["LAP_NUMBER"].sort_values().tolist() == [1, 2, 9, 10]


def test_lapnumber_keeps_car_number_text(lap_numbers):
    # "023" and "23" are different cars; NUMBER must never become a number
    df = convert_lapnumber_to_int(lap_numbers)
    assert df["NUMBER"].tolist() == ["023", "7", "023", "7"]
    assert not pd.api.types.is_numeric_dtype(df["NUMBER"])


def test_lapnumber_does_not_modify_input(lap_numbers):
    dtype_before = lap_numbers["LAP_NUMBER"].dtype
    convert_lapnumber_to_int(lap_numbers)
    assert lap_numbers["LAP_NUMBER"].tolist() == ["10", "2", "9", "1"]
    assert lap_numbers["LAP_NUMBER"].dtype == dtype_before


@pytest.fixture
def lap_causes():
    """Already-tidy table, so flag_lap_causes is tested on its own.
    One car, laps already in order. Rows: normal, yellow, in-lap, out-lap,
    in-lap that is also an out-lap (pitted two laps running), finish (an
    out-lap too, as it follows an in-lap). Missing values are None, as in raw."""
    return pd.DataFrame(
        {
            "NUMBER": ["023"] * 6,
            "LAP_NUMBER": [1, 2, 3, 4, 5, 6],
            "FLAG_AT_FL": ["GF", "FCY", "GF", "GF", "GF", "FF"],
            "CROSSING_FINISH_LINE_IN_PIT": [None, None, "B", None, "B", None],
            "PIT_TIME": [None, None, None, "0:01:34.013", "0:01:35.398", None],
        }
    )


def test_flags_true_on_right_laps(lap_causes):
    df = flag_lap_causes(lap_causes)
    assert df["IS_FCY"].tolist() == [False, True, False, False, False, False]
    assert df["IS_IN_LAP"].tolist() == [False, False, True, False, True, False]
    assert df["IS_OUT_LAP"].tolist() == [False, False, False, True, True, True]


def test_flags_are_bool(lap_causes):
    df = flag_lap_causes(lap_causes)
    for col in ["IS_FCY", "IS_IN_LAP", "IS_OUT_LAP"]:
        assert df[col].dtype == "bool", col


def test_flags_in_and_out_same_lap(lap_causes):
    # 20 real laps end in the pits right after a stop: both flags, not either/or
    df = flag_lap_causes(lap_causes)
    both = df.iloc[4]
    assert both["IS_IN_LAP"] and both["IS_OUT_LAP"]


def test_flags_does_not_modify_input(lap_causes):
    flag_lap_causes(lap_causes)
    assert list(lap_causes.columns) == [
        "NUMBER", "LAP_NUMBER", "FLAG_AT_FL", "CROSSING_FINISH_LINE_IN_PIT", "PIT_TIME"
    ]


@pytest.fixture
def stint_laps():
    """Already-flagged laps, so add_stint_number is tested on its own.
    "023" and "23" are different cars (text car numbers); "23" has
    back-to-back out-laps; "28" never stops (like the real car 28).
    No car has an out-lap on lap 1: that case is left open on purpose."""
    return pd.DataFrame(
        {
            "NUMBER": ["023"] * 5 + ["23"] * 5 + ["28"] * 3,
            "LAP_NUMBER": [1, 2, 3, 4, 5] * 2 + [1, 2, 3],
            "IS_OUT_LAP": [
                False, False, True, False, False,  # 023: one stop on lap 3
                False, True, True, False, True,    # 23: laps 2 and 3 back to back
                False, False, False,               # 28: no stops
            ],
        }
    )


# stints in lap order for each car of the stint_laps fixture
EXPECTED_STINTS = {
    "023": [1, 1, 2, 2, 2],
    "23": [1, 2, 3, 3, 4],
    "28": [1, 1, 1],
}


def stints_by_car(df: pd.DataFrame) -> dict:
    """STINT values in lap order for each car, so checks don't depend on row order."""
    ordered = df.sort_values(["NUMBER", "LAP_NUMBER"])
    return ordered.groupby("NUMBER")["STINT"].apply(list).to_dict()


def test_stint_goes_up_at_each_out_lap(stint_laps):
    df = add_stint_number(stint_laps)
    assert stints_by_car(df)["023"] == EXPECTED_STINTS["023"]


def test_stint_each_car_starts_at_1(stint_laps):
    df = add_stint_number(stint_laps)
    first = df.sort_values("LAP_NUMBER").groupby("NUMBER")["STINT"].first()
    assert (first == 1).all()


def test_stint_no_stops_stays_at_1(stint_laps):
    df = add_stint_number(stint_laps)
    assert stints_by_car(df)["28"] == [1, 1, 1]


def test_stint_back_to_back_out_laps(stint_laps):
    # each out-lap starts a new stint, even if the stint before lasted 1 lap
    df = add_stint_number(stint_laps)
    assert stints_by_car(df)["23"] == EXPECTED_STINTS["23"]


def test_stint_scrambled_input_order(stint_laps):
    # rows shuffled (fixed seed so the test always sees the same order)
    scrambled = stint_laps.sample(frac=1, random_state=0)
    assert scrambled["LAP_NUMBER"].tolist() != stint_laps["LAP_NUMBER"].tolist()
    df = add_stint_number(scrambled)
    assert stints_by_car(df) == EXPECTED_STINTS


def test_stint_does_not_modify_input(stint_laps):
    before = stint_laps.copy()
    add_stint_number(stint_laps)
    pd.testing.assert_frame_equal(stint_laps, before)  # same columns, rows, order


@pytest.fixture
def restart_laps():
    """Already-flagged laps, so flag_restart_laps is tested on its own.
    "023": two yellow periods with one green lap between them.
    "23": ends under yellow. Car numbers sort as text ("023", "23", "7"),
    so "7"'s lap 1 (green) comes right after "23"'s last (yellow) row:
    without groupby, "7" lap 1 would wrongly be flagged a restart.
    "7": ends under yellow too, and is the last car."""
    return pd.DataFrame(
        {
            "NUMBER": ["023"] * 6 + ["7"] * 3 + ["23"] * 4,
            "LAP_NUMBER": [1, 2, 3, 4, 5, 6] + [1, 2, 3] + [1, 2, 3, 4],
            "IS_FCY": [
                False, True, True, False, True, False,  # 023: restarts on laps 4 and 6
                False, False, True,                     # 7: ends under yellow
                False, True, False, True,               # 23: restart on lap 3, ends under yellow
            ],
        }
    )


# restart flags in lap order for each car of the restart_laps fixture
EXPECTED_RESTARTS = {
    "023": [False, False, False, True, False, True],
    "7": [False, False, False],
    "23": [False, False, True, False],
}


def restarts_by_car(df: pd.DataFrame) -> dict:
    """IS_RESTART values in lap order for each car, so checks don't depend on row order."""
    ordered = df.sort_values(["NUMBER", "LAP_NUMBER"])
    return ordered.groupby("NUMBER")["IS_RESTART"].apply(list).to_dict()


def test_restart_on_first_green_lap_after_fcy(restart_laps):
    df = clean.flag_restart_laps(restart_laps)
    assert restarts_by_car(df)["023"] == EXPECTED_RESTARTS["023"]


def test_restart_never_on_first_lap(restart_laps):
    df = clean.flag_restart_laps(restart_laps)
    first = df.sort_values("LAP_NUMBER").groupby("NUMBER")["IS_RESTART"].first()
    assert not first.any()


def test_restart_cars_do_not_leak(restart_laps):
    # "23" ends under yellow and, after sorting, the next row is "7" lap 1 (green)
    df = clean.flag_restart_laps(restart_laps)
    assert restarts_by_car(df) == EXPECTED_RESTARTS


def test_restart_scrambled_input_order(restart_laps):
    # rows shuffled (fixed seed so the test always sees the same order)
    scrambled = restart_laps.sample(frac=1, random_state=0)
    assert scrambled["LAP_NUMBER"].tolist() != restart_laps["LAP_NUMBER"].tolist()
    df = clean.flag_restart_laps(scrambled)
    assert restarts_by_car(df) == EXPECTED_RESTARTS


def test_restart_is_bool(restart_laps):
    # the shift leaves each car's first lap empty; it must be filled, not NaN
    df = clean.flag_restart_laps(restart_laps)
    assert df["IS_RESTART"].dtype == "bool"


def test_restart_does_not_modify_input(restart_laps):
    before = restart_laps.copy()
    clean.flag_restart_laps(restart_laps)
    pd.testing.assert_frame_equal(restart_laps, before)  # same columns, rows, order


def test_run_writes_laps_clean(raw_laps, tmp_path, capsys):
    interim = tmp_path / "interim"
    interim.mkdir()
    raw_laps.to_parquet(interim / "laps.parquet", index=False)
    cfg = {
        "paths": {"interim": interim},
        "files": {"laps": "laps.parquet", "laps_clean": "laps_clean.parquet"},
        "classes": ["GTD", "GTDPRO"],
        "race_start_utc": "2026-01-24 18:40:27.399",
    }
    run(cfg)

    out = pd.read_parquet(interim / "laps_clean.parquet")
    assert list(out.columns) == [
        "NUMBER", "LAP_NUMBER", "LAP_TIME", "CROSSING_FINISH_LINE_IN_PIT",
        "ELAPSED", "PIT_TIME", "CLASS", "FLAG_AT_FL",
        "LAP_TIME_SEC", "ELAPSED_SEC", "LAP_END_UTC",
        "IS_FCY", "IS_IN_LAP", "IS_OUT_LAP", "STINT", "IS_RESTART",
    ]
    assert out["CLASS"].tolist() == ["GTD", "GTDPRO"]  # GTP row dropped
    assert "GTP" not in out["CLASS"].tolist()
    assert out["NUMBER"].tolist() == ["023", "23"]  # text survives parquet
    assert out["LAP_NUMBER"].dtype == "int64"  # integer survives parquet
    assert out["LAP_NUMBER"].tolist() == [1, 1]
    # 023: in-lap under yellow; 23: green out-lap
    assert out["IS_FCY"].tolist() == [True, False]
    assert out["IS_IN_LAP"].tolist() == [True, False]
    assert out["IS_OUT_LAP"].tolist() == [False, True]
    for col in ["IS_FCY", "IS_IN_LAP", "IS_OUT_LAP", "IS_RESTART"]:
        assert out[col].dtype == "bool", col  # bool survives parquet
    # approx: decimals in binary may differ in the last digits
    assert out["LAP_TIME_SEC"].tolist() == pytest.approx([175.481, 107.123])
    # one M:SS and one H:MM:SS value survive the class filter
    assert out["ELAPSED_SEC"].tolist() == pytest.approx([175.481, 37898.037])
    # race start + ELAPSED_SEC; the second lap ends on the next UTC day
    expected_end = pd.to_datetime(
        ["2026-01-24 18:43:22.880", "2026-01-25 05:12:05.436"], utc=True
    )
    gap = (out["LAP_END_UTC"] - expected_end).abs()
    assert (gap <= pd.Timedelta("1ms")).all()  # float seconds, ~1 ms tolerance
    assert str(out["LAP_END_UTC"].dt.tz) == "UTC"  # time zone survives parquet
    assert "Saved 2 rows" in capsys.readouterr().out
