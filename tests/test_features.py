from itertools import product

import pandas as pd
import pytest

from gt3pace import features  # module import: new functions looked up at call time
from gt3pace.features import add_is_clean, add_lap_in_stint, run

FLAGS = ["IS_FCY", "IS_IN_LAP", "IS_OUT_LAP", "IS_RESTART"]
N_COMBOS = 2 ** len(FLAGS)  # every True/False combination of the flags


@pytest.fixture
def lap_flags():
    """Already-flagged laps, so add_is_clean is tested on its own.
    All 16 combinations of the four flags; product() starts with all False,
    so only row 0 (no flag set) is clean.
    4 cars x 4 laps, two 2-lap stints each, rows already in car/lap order
    (run sorts by NUMBER, LAP_NUMBER, so row checks below stay valid)."""
    combos = list(product([False, True], repeat=len(FLAGS)))
    df = pd.DataFrame(combos, columns=FLAGS)
    df.insert(0, "NUMBER", [car for car in ["023", "23", "28", "7"] for _ in range(4)])
    df.insert(1, "LAP_NUMBER", [1, 2, 3, 4] * 4)
    df.insert(2, "STINT", [1, 1, 2, 2] * 4)
    return df


def test_fixture_covers_all_combinations(lap_flags):
    # guards the fixture itself: 16 distinct rows, one per combination
    assert len(lap_flags[FLAGS].drop_duplicates()) == N_COMBOS


def test_is_clean_only_when_all_flags_false(lap_flags):
    df = add_is_clean(lap_flags)
    assert df["IS_CLEAN"].tolist() == [True] + [False] * (N_COMBOS - 1)


@pytest.mark.parametrize("flag", FLAGS)
def test_any_single_flag_makes_lap_unclean(flag):
    one_flag = pd.DataFrame({f: [f == flag] for f in FLAGS})
    df = add_is_clean(one_flag)
    assert df["IS_CLEAN"].tolist() == [False]


def test_restart_laps_never_clean(lap_flags):
    # whatever the other flags say, a restart lap is behind the safety car
    df = add_is_clean(lap_flags)
    restarts = df[df["IS_RESTART"]]
    assert len(restarts) == N_COMBOS // 2
    assert not restarts["IS_CLEAN"].any()


def test_is_clean_is_bool(lap_flags):
    df = add_is_clean(lap_flags)
    assert df["IS_CLEAN"].dtype == "bool"


def test_is_clean_does_not_modify_input(lap_flags):
    before = lap_flags.copy()
    add_is_clean(lap_flags)
    pd.testing.assert_frame_equal(lap_flags, before)  # no IS_CLEAN leaked in


def test_run_writes_features(lap_flags, tmp_path, capsys):
    interim = tmp_path / "interim"
    interim.mkdir()
    processed = tmp_path / "processed"  # not created: run must make it
    lap_flags.to_parquet(interim / "laps_clean.parquet", index=False)
    cfg = {
        "paths": {"interim": interim, "processed": processed},
        "files": {
            "laps_clean": "laps_clean.parquet",
            "features": "features.parquet",
        },
    }
    run(cfg)

    out_path = processed / "features.parquet"
    assert out_path.is_file()
    out = pd.read_parquet(out_path)
    assert list(out.columns) == [
        "NUMBER", "LAP_NUMBER", "STINT", *FLAGS,
        "IS_CLEAN", "LAP_IN_STINT", "GREEN_LAP_IN_STINT",
    ]
    assert out["IS_CLEAN"].tolist() == [True] + [False] * (N_COMBOS - 1)
    assert out["IS_CLEAN"].dtype == "bool"  # bool survives parquet
    assert out["LAP_IN_STINT"].tolist() == [1, 2, 1, 2] * 4
    assert out["LAP_IN_STINT"].dtype == "int64"  # integer survives parquet
    # product() puts IS_FCY first: cars 023 and 23 all green, 28 and 7 all yellow
    assert out["GREEN_LAP_IN_STINT"].tolist() == [1, 2, 1, 2] * 2 + [0] * 8
    assert out["GREEN_LAP_IN_STINT"].dtype == "int64"
    assert out["NUMBER"].tolist() == lap_flags["NUMBER"].tolist()  # text survives
    assert f"Saved {N_COMBOS} rows" in capsys.readouterr().out


@pytest.fixture
def stint_laps():
    """Laps with stints already numbered, so add_lap_in_stint is tested on its own.
    "023" and "23" are different cars (text car numbers); "23" has a
    1-lap stint; "28" never stops. Rows are in car/lap order here."""
    return pd.DataFrame(
        {
            "NUMBER": ["023"] * 5 + ["23"] * 5 + ["28"] * 3,
            "LAP_NUMBER": [1, 2, 3, 4, 5] * 2 + [1, 2, 3],
            "STINT": [
                1, 1, 2, 2, 2,  # 023: new stint on lap 3
                1, 2, 3, 3, 4,  # 23: lap 2 is a 1-lap stint
                1, 1, 1,        # 28: no stops
            ],
        }
    )


# LAP_IN_STINT in lap order for each car of the stint_laps fixture
EXPECTED_LAP_IN_STINT = {
    "023": [1, 2, 1, 2, 3],
    "23": [1, 1, 1, 2, 1],
    "28": [1, 2, 3],
}


def lap_in_stint_by_car(df: pd.DataFrame) -> dict:
    """LAP_IN_STINT values in lap order for each car, so checks don't depend on row order."""
    ordered = df.sort_values(["NUMBER", "LAP_NUMBER"])
    return ordered.groupby("NUMBER")["LAP_IN_STINT"].apply(list).to_dict()


def test_lap_in_stint_resets_at_new_stint(stint_laps):
    df = add_lap_in_stint(stint_laps)
    assert lap_in_stint_by_car(df)["023"] == EXPECTED_LAP_IN_STINT["023"]
    first = df.sort_values("LAP_NUMBER").groupby(["NUMBER", "STINT"])["LAP_IN_STINT"].first()
    assert (first == 1).all()  # every stint of every car starts at 1


def test_lap_in_stint_each_car_starts_at_1(stint_laps):
    df = add_lap_in_stint(stint_laps)
    first = df.sort_values("LAP_NUMBER").groupby("NUMBER")["LAP_IN_STINT"].first()
    assert (first == 1).all()


def test_lap_in_stint_cars_do_not_leak(stint_laps):
    # all cars share STINT 1: grouping by STINT alone would keep counting across cars
    df = add_lap_in_stint(stint_laps)
    assert lap_in_stint_by_car(df) == EXPECTED_LAP_IN_STINT


def test_lap_in_stint_scrambled_input_order(stint_laps):
    # rows shuffled (fixed seed so the test always sees the same order)
    scrambled = stint_laps.sample(frac=1, random_state=0)
    assert scrambled["LAP_NUMBER"].tolist() != stint_laps["LAP_NUMBER"].tolist()
    df = add_lap_in_stint(scrambled)
    assert lap_in_stint_by_car(df) == EXPECTED_LAP_IN_STINT


def test_lap_in_stint_does_not_modify_input(stint_laps):
    before = stint_laps.copy()
    add_lap_in_stint(stint_laps)
    pd.testing.assert_frame_equal(stint_laps, before)  # same columns, rows, order


def test_lap_in_stint_is_int(stint_laps):
    df = add_lap_in_stint(stint_laps)
    assert df["LAP_IN_STINT"].dtype == "int64"


@pytest.fixture
def green_stint_laps():
    """Laps with stints and yellow flags, so add_green_lap_in_stint is tested on its own.
    "023": stint 1 has a yellow lap in the middle; stint 2 starts under yellow.
    "23": all green, so the count equals LAP_IN_STINT.
    "7": lap 1 under yellow, then a new stint. All cars share STINT 1."""
    return pd.DataFrame(
        {
            "NUMBER": ["023"] * 6 + ["23"] * 4 + ["7"] * 3,
            "LAP_NUMBER": [1, 2, 3, 4, 5, 6] + [1, 2, 3, 4] + [1, 2, 3],
            "STINT": [1, 1, 1, 2, 2, 2] + [1, 1, 1, 1] + [1, 2, 2],
            "IS_FCY": [
                False, True, False, True, True, False,  # 023
                False, False, False, False,             # 23
                True, False, False,                     # 7
            ],
        }
    )


# GREEN_LAP_IN_STINT in lap order for each car of the green_stint_laps fixture
EXPECTED_GREEN = {
    "023": [1, 1, 2, 0, 0, 1],
    "23": [1, 2, 3, 4],
    "7": [0, 1, 2],
}


def green_by_car(df: pd.DataFrame) -> dict:
    """GREEN_LAP_IN_STINT values in lap order for each car, so checks don't depend on row order."""
    ordered = df.sort_values(["NUMBER", "LAP_NUMBER"])
    return ordered.groupby("NUMBER")["GREEN_LAP_IN_STINT"].apply(list).to_dict()


def test_green_lap_counts_only_non_fcy_laps(green_stint_laps):
    # 023 stint 1: the yellow lap 2 does not add; stint 2 restarts the count
    df = features.add_green_lap_in_stint(green_stint_laps)
    assert green_by_car(df)["023"] == EXPECTED_GREEN["023"]


def test_green_lap_starts_at_1_on_first_green_lap(green_stint_laps):
    df = features.add_green_lap_in_stint(green_stint_laps)
    green = df[~df["IS_FCY"]].sort_values("LAP_NUMBER")
    first = green.groupby(["NUMBER", "STINT"])["GREEN_LAP_IN_STINT"].first()
    assert (first == 1).all()


def test_green_lap_zero_before_first_green_lap(green_stint_laps):
    # "running count" reading: yellow laps before a stint's first green lap are 0
    df = features.add_green_lap_in_stint(green_stint_laps)
    by_car = green_by_car(df)
    assert by_car["023"][3:5] == [0, 0]  # stint 2 opens with two yellow laps
    assert by_car["7"][0] == 0           # car's first lap is yellow


def test_green_lap_cars_do_not_leak(green_stint_laps):
    # all cars share STINT 1: grouping by STINT alone would keep counting across cars
    df = features.add_green_lap_in_stint(green_stint_laps)
    assert green_by_car(df) == EXPECTED_GREEN


def test_green_lap_scrambled_input_order(green_stint_laps):
    # rows shuffled (fixed seed so the test always sees the same order)
    scrambled = green_stint_laps.sample(frac=1, random_state=0)
    assert scrambled["LAP_NUMBER"].tolist() != green_stint_laps["LAP_NUMBER"].tolist()
    df = features.add_green_lap_in_stint(scrambled)
    assert green_by_car(df) == EXPECTED_GREEN


def test_green_lap_does_not_modify_input(green_stint_laps):
    before = green_stint_laps.copy()
    features.add_green_lap_in_stint(green_stint_laps)
    pd.testing.assert_frame_equal(green_stint_laps, before)  # same columns, rows, order


def test_green_lap_is_int(green_stint_laps):
    df = features.add_green_lap_in_stint(green_stint_laps)
    assert df["GREEN_LAP_IN_STINT"].dtype == "int64"
