"""Guard tests for .claude/hooks/protect_owned_paths.py.

Feeds fake PreToolUse events to the hook as a subprocess, against the real
.claude/settings.json, and checks the exit code. Nothing is ever written:
the hook only inspects the event.
"""

import importlib.util
import json
import os
import subprocess
import sys

import pytest

from gt3pace.config import find_repo_root

ROOT = find_repo_root()
HOOK = ROOT / ".claude" / "hooks" / "protect_owned_paths.py"

# Exit codes come from the hook itself, so the tests track its protocol.
_spec = importlib.util.spec_from_file_location("protect_owned_paths", HOOK)
_hook = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_hook)
ALLOW, BLOCK = _hook.ALLOW_EXIT, _hook.BLOCK_EXIT


def p(*parts: str) -> str:
    return str(ROOT.joinpath(*parts))


CASES = [
    # Owner-only: always blocked
    ("write_raw_new_file", "Write", {"file_path": p("data", "raw", "daytona-2026", "x.csv")}, BLOCK),
    ("edit_raw_uppercase", "Edit", {"file_path": p("DATA", "RAW", "daytona-2026", "26_Weather_Race.csv")}, BLOCK),
    ("edit_raw_traversal", "Edit", {"file_path": p("data", "raw", "..", "raw", "daytona-2026", "x.csv")}, BLOCK),
    ("write_bi", "Write", {"file_path": p("bi", "model.pbip")}, BLOCK),
    ("edit_settings", "Edit", {"file_path": p(".claude", "settings.json")}, BLOCK),
    ("edit_hook_itself", "Edit", {"file_path": p(".claude", "hooks", "protect_owned_paths.py")}, BLOCK),
    ("edit_claude_md", "Edit", {"file_path": p("CLAUDE.md")}, BLOCK),
    # Owner-only code: ingest, clean and SQL (CLAUDE.md, Rules + Who writes what)
    ("edit_ingest_py", "Edit", {"file_path": p("src", "gt3pace", "ingest.py")}, BLOCK),
    ("edit_clean_py", "Edit", {"file_path": p("src", "gt3pace", "clean.py")}, BLOCK),
    ("write_sql", "Write", {"file_path": p("sql", "q.sql")}, BLOCK),
    # Free to write
    ("write_tests", "Write", {"file_path": p("tests", "test_new.py")}, ALLOW),
    ("write_outside_project", "Write", {"file_path": str(ROOT.parent / "other.txt")}, ALLOW),
    # Shell commands
    ("powershell_set_content_raw", "PowerShell", {"command": r"Set-Content data\raw\x.csv 'y'"}, BLOCK),
    ("bash_redirect_raw", "Bash", {"command": "echo y > data/raw/x.csv"}, BLOCK),
    ("bash_cat_raw_readonly", "Bash", {"command": "cat data/raw/daytona-2026/26_Weather_Race.csv"}, ALLOW),
]


def run_hook(tool: str, tool_input: dict) -> subprocess.CompletedProcess:
    event = json.dumps({"tool_name": tool, "tool_input": tool_input})
    env = {**os.environ, "CLAUDE_PROJECT_DIR": str(ROOT)}
    return subprocess.run(
        [sys.executable, str(HOOK)], input=event, capture_output=True, text=True, env=env
    )


@pytest.mark.parametrize(
    "tool, tool_input, expected",
    [c[1:] for c in CASES],
    ids=[c[0] for c in CASES],
)
def test_hook_decision(tool, tool_input, expected):
    result = run_hook(tool, tool_input)
    assert result.returncode == expected, result.stderr
