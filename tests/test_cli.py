import pytest

from gt3pace import cli
from gt3pace.models.stage import run as models_run


def test_stages_defined():
    assert cli.STAGES, "STAGES is empty"
    assert len(set(cli.STAGES)) == len(cli.STAGES), "duplicate stage names"
    assert "all" not in cli.STAGES, "'all' is reserved for the full pipeline"


def test_help_exits_zero():
    with pytest.raises(SystemExit) as exc:
        cli.main(["--help"])
    assert exc.value.code == 0


def test_unknown_stage_is_rejected():
    with pytest.raises(SystemExit) as exc:
        cli.main(["no-such-stage"])
    assert exc.value.code == 2


def test_all_runs_every_stage_in_order(monkeypatch, capsys):
    monkeypatch.setattr(cli, "RUNNERS", {})
    assert cli.main(["all"]) == 0
    lines = capsys.readouterr().out.splitlines()
    assert [line.split(":")[0] for line in lines] == cli.STAGES


def test_single_stage_runs_only_that_stage(monkeypatch, capsys):
    monkeypatch.setattr(cli, "RUNNERS", {})
    first = cli.STAGES[0]
    cli.main([first])
    assert capsys.readouterr().out.splitlines() == [f"{first}: not implemented yet"]


def test_registered_runner_gets_config(monkeypatch):
    calls = []
    first = cli.STAGES[0]
    monkeypatch.setitem(cli.RUNNERS, first, lambda cfg: calls.append(cfg["event"]))
    cli.main([first])
    assert calls == ["daytona-2026"]


def test_models_runner_registered_and_gets_config(monkeypatch):
    assert cli.RUNNERS["models"] is models_run  # wired to the real stage function
    calls = []
    monkeypatch.setitem(cli.RUNNERS, "models", lambda cfg: calls.append(cfg["event"]))
    cli.main(["models"])
    assert calls == ["daytona-2026"]
