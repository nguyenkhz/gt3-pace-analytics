from itertools import product

import pandas as pd
import pytest

from gt3pace.features import add_is_clean, run

FLAGS = ["IS_FCY", "IS_IN_LAP", "IS_OUT_LAP", "IS_RESTART"]
N_COMBOS = 2 ** len(FLAGS)  # every True/False combination of the flags


@pytest.fixture
def lap_flags():
    """Already-flagged laps, so add_is_clean is tested on its own.
    All 16 combinations of the four flags; product() starts with all False,
    so only row 0 (no flag set) is clean."""
    combos = list(product([False, True], repeat=len(FLAGS)))
    df = pd.DataFrame(combos, columns=FLAGS)
    df.insert(0, "NUMBER", ["023", "23", "7", "28"] * (N_COMBOS // 4))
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
    assert list(out.columns) == ["NUMBER", *FLAGS, "IS_CLEAN"]
    assert out["IS_CLEAN"].tolist() == [True] + [False] * (N_COMBOS - 1)
    assert out["IS_CLEAN"].dtype == "bool"  # bool survives parquet
    assert out["NUMBER"].tolist() == lap_flags["NUMBER"].tolist()  # text survives
    assert f"Saved {N_COMBOS} rows" in capsys.readouterr().out
