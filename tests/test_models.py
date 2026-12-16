import pandas as pd

from gt3pace.models.stage import run


def test_run_reads_features(tmp_path, capsys):
    processed = tmp_path / "processed"
    processed.mkdir()
    laps = pd.DataFrame({"NUMBER": ["023", "23", "7"], "LAP_NUMBER": [1, 1, 1]})
    laps.to_parquet(processed / "features.parquet", index=False)
    cfg = {
        "paths": {"processed": processed},
        "files": {"features": "features.parquet"},
    }
    run(cfg)

    assert "Read 3 rows" in capsys.readouterr().out
    assert sorted(p.name for p in processed.iterdir()) == ["features.parquet"]  # saves nothing
