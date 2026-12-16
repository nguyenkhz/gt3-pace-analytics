"""Command-line entry point: `uv run gt3pace <stage>` or `uv run gt3pace all`."""

import argparse
from collections.abc import Callable

from gt3pace import clean, features, ingest
from gt3pace.config import load_config
from gt3pace.models.stage import run as models_run

# Pipeline stages, in the order `gt3pace all` runs them.
STAGES: list[str] = ["ingest","clean","features","models","report"]

# Stage name -> function that takes the loaded config dict.
# Add an entry once a stage has real code.
RUNNERS: dict[str, Callable[[dict], None]] = {
    "ingest": ingest.run,
    "clean": clean.run,
    "features": features.run,
    "models": models_run,
}

def run_stage(name: str, cfg: dict) -> None:
    """Run one stage, or report that it has no runner yet."""
    runner = RUNNERS.get(name)
    if runner is None:
        print(f"{name}: not implemented yet")
        return
    print(f"{name}: running")
    runner(cfg)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="gt3pace", description="GT3 Pace Analytics pipeline."
    )
    parser.add_argument(
        "--config", help="path to a config YAML (default: config.yaml at repo root)"
    )
    sub = parser.add_subparsers(dest="command", required=True, metavar="COMMAND")
    sub.add_parser("all", help="run every stage in order")
    for name in STAGES:
        sub.add_parser(name, help=f"run the {name} stage only")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    cfg = load_config(args.config)
    names = STAGES if args.command == "all" else [args.command]
    for name in names:
        run_stage(name, cfg)
    return 0
