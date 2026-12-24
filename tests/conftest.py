"""Shared test helpers: run the real CLI against a temp git project."""

from __future__ import annotations

import json
import os
import shlex
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent
PLUGIN = REPO / "plugins" / "factory"
CLI = PLUGIN / "bin" / "factory"

sys.path.insert(0, str(PLUGIN))


def _detached(command: list[str], env: dict, cwd: Path, follower: int) -> tuple[int, str]:
    """Run command with the terminal on stdin and init as its grandparent, as from the director's own shell:
    no process above it is a claude, whoever runs the tests."""
    with tempfile.TemporaryDirectory() as tmp:
        out, code = Path(tmp) / "out", Path(tmp) / "code"
        job = (f"exec 3<&0; ({shlex.join(command)} <&3 >{shlex.quote(str(out))} 2>/dev/null; "
               f"echo $? >{shlex.quote(str(code))}.tmp; mv {shlex.quote(str(code))}.tmp {shlex.quote(str(code))}) &")
        subprocess.run(["/bin/sh", "-c", job], stdin=follower, env=env, cwd=cwd, check=True)
        for _ in range(1200):
            if code.is_file():
                return int(code.read_text()), out.read_text()
            time.sleep(0.05)
    raise TimeoutError(shlex.join(command))


def _under_claude(command: list[str], env: dict, cwd: Path, follower: int) -> tuple[int, str]:
    """Run command with the terminal on stdin below a process named claude (a python linked as claude)."""
    with tempfile.TemporaryDirectory() as tmp:
        link = Path(tmp) / "claude"
        link.symlink_to(sys.executable)
        relay = "import subprocess, sys; sys.exit(subprocess.run(sys.argv[1:]).returncode)"
        proc = subprocess.run([str(link), "-c", relay, *command], stdin=follower, capture_output=True, text=True,
                              env=env, cwd=cwd)
        return proc.returncode, proc.stdout


def run_cli(project: Path, *args: str, stdin: str | None = None, env: dict | None = None,
            tty: bool | str = False):
    """Run the factory CLI; return (exit_code, parsed JSON or None, raw stdout).

    tty=True: a pseudo-terminal on stdin and no claude process above, as the director's shell.
    tty="claude": a pseudo-terminal on stdin below a process named claude, as an agent's pty wrapper."""
    full_env = {**os.environ, "FACTORY_NOW": "2026-01-01T00:00:00Z", **(env or {})}
    full_env.pop("CLAUDE_PROJECT_DIR", None)
    for name in ("FACTORY_UNATTENDED", "CLAUDE_CODE_SESSION_ID"):
        if not (env and name in env):
            full_env.pop(name, None)
    if env and "CLAUDE_PROJECT_DIR" in env:
        full_env["CLAUDE_PROJECT_DIR"] = env["CLAUDE_PROJECT_DIR"]
    command = [sys.executable, str(CLI), "--project", str(project), *args]
    if tty:
        if not (env and "CLAUDECODE" in env):
            full_env.pop("CLAUDECODE", None)
        leader, follower = os.openpty()
        try:
            run = _under_claude if tty == "claude" else _detached
            code, stdout = run(command, full_env, project, follower)
        finally:
            os.close(leader)
            os.close(follower)
    else:
        proc = subprocess.run(command, input=stdin, capture_output=True, text=True, env=full_env, cwd=project)
        code, stdout = proc.returncode, proc.stdout
    out = stdout.strip()
    data = json.loads(out) if out else None
    return code, data, stdout


RED = "# run: test -f built.txt\n"  # an example that fails until the change is there


def lock_examples(project: Path, ticket: str) -> None:
    """Freeze without the trial run (freeze_check.py), as a ticket from an older version was."""
    from factory_cli import tickets
    from factory_cli.common import Context
    tickets.freeze(Context(project=project, plugin_root=PLUGIN), ticket)


def git(project: Path, *args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=project, capture_output=True, text=True, check=True,
    ).stdout.strip()


@pytest.fixture
def project(tmp_path: Path) -> Path:
    """An empty git repo on branch main with one commit."""
    root = tmp_path / "proj"
    root.mkdir()
    git(root, "init", "-q", "-b", "main")
    git(root, "config", "user.email", "test@example.com")
    git(root, "config", "user.name", "Test")
    (root / "README.md").write_text("test\n")
    git(root, "add", ".")
    git(root, "commit", "-q", "-m", "init")
    return root


@pytest.fixture
def cli():
    return run_cli
