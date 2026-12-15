import pandas as pd
import pytest

from gt3pace.features import add_is_clean, run

FLAGS = ["IS_FCY", "IS_IN_LAP", "IS_OUT_LAP"]


@pytest.fixture
def lap_flags():
    """Already-flagged laps, so add_is_clean is tested on its own.
    All 8 combinations of the three flags; only row 0 (no flag set) is clean."""
    return pd.DataFrame(
        {
            "NUMBER": ["023", "23", "7", "28", "023", "23", "7", "28"],
            "IS_FCY":     [False, True,  False, False, True,  True,  False, True],
            "IS_IN_LAP":  [False, False, True,  False, True,  False, True,  True],
            "IS_OUT_LAP": [False, False, False, True,  False, True,  True,  True],
        }
    )


def test_is_clean_only_when_all_flags_false(lap_flags):
    df = add_is_clean(lap_flags)
    assert df["IS_CLEAN"].tolist() == [True] + [False] * 7


@pytest.mark.parametrize("flag", FLAGS)
def test_any_single_flag_makes_lap_unclean(flag):
    one_flag = pd.DataFrame({f: [f == flag] for f in FLAGS})
    df = add_is_clean(one_flag)
    assert df["IS_CLEAN"].tolist() == [False]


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
    assert out["IS_CLEAN"].tolist() == [True] + [False] * 7
    assert out["IS_CLEAN"].dtype == "bool"  # bool survives parquet
    assert out["NUMBER"].tolist() == lap_flags["NUMBER"].tolist()  # text survives
    assert "Saved 8 rows" in capsys.readouterr().out
