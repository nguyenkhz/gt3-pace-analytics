import pandas as pd
import pytest

from gt3pace.models.stage import keep_clean_laps, run


@pytest.fixture
def mixed_laps():
    """Laps already flagged IS_CLEAN, so keep_clean_laps is tested on its own.
    Rows deliberately not in car/lap order, so a filter that sorts would show up.
    Clean laps: rows 1, 3 and 4 ("23" lap 2, "023" lap 1, "7" lap 3)."""
    return pd.DataFrame(
        {
            "NUMBER": ["23", "23", "023", "023", "7", "7"],
            "LAP_NUMBER": [1, 2, 2, 1, 3, 1],
            "LAP_TIME_SEC": [110.5, 101.2, 140.0, 100.9, 102.3, 180.4],
            "IS_CLEAN": [False, True, False, True, True, False],
        }
    )


def test_keep_clean_laps_keeps_only_clean(mixed_laps):
    df = keep_clean_laps(mixed_laps)
    assert len(df) == 3
    assert df["IS_CLEAN"].all()


def test_keep_clean_laps_keeps_columns_and_row_order(mixed_laps):
    df = keep_clean_laps(mixed_laps)
    assert list(df.columns) == list(mixed_laps.columns)  # no columns added or dropped
    assert list(zip(df["NUMBER"], df["LAP_NUMBER"])) == [("23", 2), ("023", 1), ("7", 3)]
    pd.testing.assert_frame_equal(df, mixed_laps.iloc[[1, 3, 4]])  # same rows, same values


def test_keep_clean_laps_does_not_modify_input(mixed_laps):
    before = mixed_laps.copy()
    keep_clean_laps(mixed_laps)
    pd.testing.assert_frame_equal(mixed_laps, before)  # unclean rows still there


def test_run_reads_features(tmp_path, capsys):
    processed = tmp_path / "processed"
    processed.mkdir()
    laps = pd.DataFrame(
        {"NUMBER": ["023", "23", "7"], "LAP_NUMBER": [1, 1, 1], "IS_CLEAN": [True, False, True]}
    )
    laps.to_parquet(processed / "features.parquet", index=False)
    cfg = {
        "paths": {"processed": processed},
        "files": {"features": "features.parquet"},
    }
    run(cfg)

    out = capsys.readouterr().out
    assert "Read 3 rows" in out
    assert "Kept 2 clean laps of 3" in out
    assert sorted(p.name for p in processed.iterdir()) == ["features.parquet"]  # saves nothing
