"""PreToolUse guard: stop Claude from writing to owner-only paths.

The protected paths are the ``Edit(...)`` rules in ``permissions.deny`` of
``.claude/settings.json`` (one list, kept in config). Claude Code passes the
pending tool call as JSON on stdin. Exit 0 lets it through; exit 2 blocks it
and stderr is shown to Claude as the reason. Any crash exits 1, which the
hook entry's ``onFailure: "block"`` turns into a block (fail closed).

Stdlib only: runs on the global ``python``, independent of the project venv.
"""

import fnmatch
import json
import os
import re
import sys
from pathlib import Path

ALLOW_EXIT = 0
BLOCK_EXIT = 2  # Claude Code hook protocol: 2 = block the tool call
FILE_TOOLS = {"Edit", "Write", "NotebookEdit"}
SHELL_TOOLS = {"Bash", "PowerShell"}
EDIT_RULE = re.compile(r"^Edit\((.+)\)$")
REASON = (
    "Blocked by .claude/hooks/protect_owned_paths.py: '{target}' is an "
    "owner-only path (see CLAUDE.md). Claude may only explain, review and "
    "write tests for it. Propose the change in chat instead."
)


def load_patterns(root: Path) -> list[str]:
    """Lowercase, root-relative globs from the Edit(...) deny rules."""
    settings_file = root / ".claude" / "settings.json"
    settings = json.loads(settings_file.read_text(encoding="utf-8"))
    patterns = []
    for rule in settings.get("permissions", {}).get("deny", []):
        match = EDIT_RULE.match(rule)
        if match:
            patterns.append(match.group(1).lstrip("/").lower())
    return patterns


def project_relative(file_path: str, root: Path) -> str | None:
    """Lowercase posix path relative to root, or None if outside the project.

    realpath collapses '..' and links; normcase lowercases and unifies
    slashes on Windows, so 'C:\\X\\..\\Src' and 'c:/src' compare equal.
    """
    abs_root = os.path.normcase(os.path.realpath(root))
    abs_path = os.path.normcase(os.path.realpath(os.path.join(root, file_path)))
    try:
        if os.path.commonpath([abs_path, abs_root]) != abs_root:
            return None
    except ValueError:  # different drives
        return None
    return os.path.relpath(abs_path, abs_root).replace("\\", "/")


def path_prefixes(patterns: list[str]) -> list[str]:
    """Plain-text forms of the globs for substring search in shell commands.

    'data/raw/**' -> 'data/raw/', 'src/gt3pace/clean.py' stays as is.
    """
    return [p.rstrip("*") for p in patterns]


def is_shell_write(command: str, prefixes: list[str]) -> bool:
    """True if a shell command looks like it writes into a protected path.

    ``command`` is already lowercased with backslashes turned into '/'.
    ``prefixes`` come from path_prefixes(), e.g. 'data/raw/', 'sql/',
    'src/gt3pace/clean.py'.
    """
    write_words = [">", "set-content", "add-content", "out-file",
                   "remove-item", "del ", "rm ", "move-item", "rename-item",
                   "mv ", "copy-item", "cp ", "new-item", "tee ", "sed -i"]
    has_write_word = any(word in command for word in write_words)
    has_protected = any(place in command for place in prefixes)
    return has_write_word and has_protected
    


def block(target: str) -> None:
    print(REASON.format(target=target), file=sys.stderr)
    sys.exit(BLOCK_EXIT)


def main() -> None:
    event = json.load(sys.stdin)
    root = Path(os.environ["CLAUDE_PROJECT_DIR"])
    patterns = load_patterns(root)
    tool = event.get("tool_name", "")
    tool_input = event.get("tool_input", {})

    if tool in FILE_TOOLS:
        target = tool_input.get("file_path") or tool_input.get("notebook_path") or ""
        rel = project_relative(target, root)
        if rel is not None and any(fnmatch.fnmatchcase(rel, p) for p in patterns):
            block(rel)
    elif tool in SHELL_TOOLS:
        command = tool_input.get("command", "").replace("\\", "/").lower()
        if is_shell_write(command, path_prefixes(patterns)):
            block(command)

    sys.exit(ALLOW_EXIT)


if __name__ == "__main__":
    main()
