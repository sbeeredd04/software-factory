"""Run acceptance cases and check commands for the gate and the red-first freeze.

An example file is a case when its name starts with accept- or reject-. Its `# run:` line
(one of the first lines) names the command that runs it, from the project root. This
module runs only pytest cases: a run line whose command is pytest (`pytest ...`,
`python3 -m pytest ...`, `uv run pytest ...`). Any other case is reported as unchecked.

Commands run without a shell: the line is split like a shell would split words, and a
line that needs a shell (&&, |, ;, redirection) is reported as an error. Nothing here
writes kernel state.
"""

from __future__ import annotations

import os
import re
import shlex
import subprocess
from pathlib import Path
from typing import Any

from factory_cli.common import Context

RUN_RE = re.compile(r"^\s*(?:#|//|--)\s*run:\s*(?P<command>\S.*?)\s*$")
HEAD_LINES = 10
SHELL_TOKENS = {"&&", "||", ";", "|", "&", ">", ">>", "<", "2>", "2>&1", "|&"}
PYTEST_NAMES = ("pytest", "py.test")
# pytest exit codes: 0 passed, 1 tests failed, 2 interrupted (collection error),
# 3 internal error, 4 usage error, 5 no tests collected.
PYTEST_RED = (1, 2)
_MISSING_PYTEST = "No module named pytest"
_DETAIL_CHARS = 300


def is_case(path: Path) -> bool:
    return path.name.startswith(("accept-", "reject-"))


def case_files(examples: Path) -> list[Path]:
    """Every accept-*/reject-* file under examples/, sorted, caches skipped."""
    if not examples.is_dir():
        return []
    return [
        path for path in sorted(examples.rglob("*"))
        if path.is_file() and is_case(path) and "__pycache__" not in path.parts and path.suffix != ".pyc"
    ]


def run_line(path: Path) -> str | None:
    """The command on the case's `# run:` line, or None."""
    try:
        with path.open(encoding="utf-8") as handle:
            for _ in range(HEAD_LINES):
                line = handle.readline()
                if not line:
                    break
                match = RUN_RE.match(line)
                if match:
                    return match.group("command")
    except (OSError, UnicodeDecodeError):
        return None
    return None


def split(command: str) -> list[str] | None:
    """argv for a command, or None when it needs a shell or does not parse."""
    try:
        argv = shlex.split(command)
    except ValueError:
        return None
    if not argv or any(token in SHELL_TOKENS for token in argv):
        return None
    return argv


def is_pytest(argv: list[str]) -> bool:
    return any(Path(token).name in PYTEST_NAMES for token in argv)


def run(ctx: Context, argv: list[str], timeout: int) -> dict[str, Any]:
    """Run argv from the project root. {exit_code, output} or {error}."""
    env = {key: value for key, value in os.environ.items() if key != "PYTEST_ADDOPTS"}
    try:
        proc = subprocess.run(
            argv, cwd=ctx.project, capture_output=True, text=True, timeout=timeout,
            env=env, stdin=subprocess.DEVNULL,
        )
    except FileNotFoundError:
        return {"error": f"command not found: {argv[0]}"}
    except PermissionError:
        return {"error": f"permission denied: {argv[0]}"}
    except subprocess.TimeoutExpired:
        return {"error": f"timed out after {timeout}s"}
    output = (proc.stdout or "") + (proc.stderr or "")
    return {"exit_code": proc.returncode, "output": output}


def tail(output: str) -> str:
    """The last non-empty line of output, cut short, for a one-line detail."""
    lines = [line.strip() for line in output.splitlines() if line.strip()]
    return lines[-1][:_DETAIL_CHARS] if lines else ""


def run_case(ctx: Context, path: Path, timeout: int) -> dict[str, Any]:
    """Run one case. result: pass, fail, error or unchecked; exit_code when it ran."""
    rel = path.relative_to(ctx.project).as_posix() if path.is_relative_to(ctx.project) else str(path)
    item: dict[str, Any] = {"check": rel, "command": "", "result": "unchecked", "detail": ""}
    command = run_line(path)
    if command is None:
        item["detail"] = "no `# run:` line"
        return item
    item["command"] = command
    argv = split(command)
    if argv is None:
        item.update(result="error", detail="the run line needs a shell or does not parse; give one command")
        return item
    if not is_pytest(argv):
        item["detail"] = "not a pytest case; the gate runs pytest cases only"
        return item
    outcome = run(ctx, argv, timeout)
    if "error" in outcome:
        item.update(result="error", detail=outcome["error"])
        return item
    code = outcome["exit_code"]
    item["exit_code"] = code
    if _MISSING_PYTEST in outcome["output"]:
        item.update(result="error", detail="pytest is not installed for this command")
    elif code == 0:
        item.update(result="pass", detail="pytest passed")
    elif code in PYTEST_RED:
        item.update(result="fail", detail=tail(outcome["output"]) or f"pytest exit {code}")
    else:
        item.update(result="error", detail=f"pytest exit {code}: {tail(outcome['output'])}; "
                    "paths in a run line are relative to the project root")
    return item


def run_check(ctx: Context, key: str, command: str, timeout: int) -> dict[str, Any]:
    """Run one configured check command. result: pass, fail or error."""
    item: dict[str, Any] = {"check": key, "command": command, "result": "error", "detail": ""}
    argv = split(command)
    if argv is None:
        item["detail"] = "the command needs a shell or does not parse; the gate runs one command without a shell"
        return item
    outcome = run(ctx, argv, timeout)
    if "error" in outcome:
        item["detail"] = outcome["error"]
        return item
    code = outcome["exit_code"]
    item["exit_code"] = code
    if code == 0:
        item.update(result="pass", detail="exit 0")
    else:
        item.update(result="fail", detail=f"exit {code}: {tail(outcome['output'])}")
    return item
