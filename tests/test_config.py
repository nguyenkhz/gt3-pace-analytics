from pathlib import Path

import pytest

from gt3pace.config import find_repo_root, load_config


def test_repo_root_holds_pyproject():
    assert (find_repo_root() / "pyproject.toml").is_file()


def test_default_config_loads():
    cfg = load_config()
    assert cfg["event"] == "daytona-2026"
    assert cfg["classes"] == ["GTD", "GTDPRO"]
    assert set(cfg["paths"]) == {"raw", "interim", "processed", "reference"}


def test_paths_are_absolute_and_under_root():
    cfg = load_config()
    for p in cfg["paths"].values():
        assert p.is_absolute()
        assert p.is_relative_to(cfg["root"])


def test_paths_ignore_working_directory(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    cfg = load_config()
    assert not cfg["paths"]["raw"].is_relative_to(tmp_path)


def test_custom_config_file(tmp_path):
    custom = tmp_path / "alt.yaml"
    custom.write_text(
        "event: test\nclasses: [GTD]\npaths:\n  raw: data/raw/test\n",
        encoding="utf-8",
    )
    cfg = load_config(custom)
    assert cfg["event"] == "test"
    assert cfg["paths"]["raw"] == find_repo_root() / "data" / "raw" / "test"


def test_raw_dir_exists():
    raw = load_config()["paths"]["raw"]
    if not raw.exists():
        pytest.skip(f"raw data not present at {raw}")
    assert any(raw.glob("*.csv"))
