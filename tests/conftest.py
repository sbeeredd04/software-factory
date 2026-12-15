"""Shared test helpers: run the real CLI against a temp git project."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent
PLUGIN = REPO / "plugins" / "factory"
CLI = PLUGIN / "bin" / "factory"

sys.path.insert(0, str(PLUGIN))


def run_cli(project: Path, *args: str, stdin: str | None = None, env: dict | None = None, tty: bool = False):
    """Run the factory CLI; return (exit_code, parsed JSON or None, raw stdout). tty: stdin is a pseudo-terminal."""
    full_env = {**os.environ, "FACTORY_NOW": "2026-01-01T00:00:00Z", **(env or {})}
    full_env.pop("CLAUDE_PROJECT_DIR", None)
    for name in ("FACTORY_UNATTENDED", "CLAUDE_CODE_SESSION_ID"):
        if not (env and name in env):
            full_env.pop(name, None)
    if env and "CLAUDE_PROJECT_DIR" in env:
        full_env["CLAUDE_PROJECT_DIR"] = env["CLAUDE_PROJECT_DIR"]
    command = [sys.executable, str(CLI), "--project", str(project), *args]
    if tty:  # the director's steps want a terminal on stdin
        leader, follower = os.openpty()
        try:
            proc = subprocess.run(command, stdin=follower, capture_output=True, text=True, env=full_env, cwd=project)
        finally:
            os.close(leader)
            os.close(follower)
    else:
        proc = subprocess.run(command, input=stdin, capture_output=True, text=True, env=full_env, cwd=project)
    out = proc.stdout.strip()
    data = json.loads(out) if out else None
    return proc.returncode, data, proc.stdout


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
