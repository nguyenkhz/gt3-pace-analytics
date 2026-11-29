"""Load config.yaml and resolve its paths against the repo root."""

from pathlib import Path

import yaml


def find_repo_root(start: Path | None = None) -> Path:
    """Walk up from `start` (default: this file) to the folder holding pyproject.toml."""
    here = (start or Path(__file__)).resolve()
    for folder in [here, *here.parents]:
        if (folder / "pyproject.toml").is_file():
            return folder
    raise FileNotFoundError(f"No pyproject.toml found above {here}")


def load_config(path: Path | str | None = None) -> dict:
    """Read the YAML config; turn every entry under `paths` into an absolute Path.

    Relative paths resolve against the repo root, not the current working
    directory, so the CLI, pytest and Streamlit all see the same folders.
    """
    root = find_repo_root()
    config_path = Path(path) if path is not None else root / "config.yaml"
    with config_path.open(encoding="utf-8") as f:
        cfg = yaml.safe_load(f)

    cfg["paths"] = {name: (root / p).resolve() for name, p in cfg["paths"].items()}
    cfg["root"] = root
    return cfg
