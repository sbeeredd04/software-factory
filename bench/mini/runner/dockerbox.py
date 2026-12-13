"""Container helpers for bench/run.py: docker commands, auth variables and the grader's box.

Standard library only; never calls a model. Auth values go in by variable name only.
"""
from __future__ import annotations

import shlex
import subprocess
import tempfile
from pathlib import Path

AUTH_ENV = ("ANTHROPIC_API_KEY", "CLAUDE_CODE_OAUTH_TOKEN")


class BenchError(RuntimeError):
    pass


def sh(args: list[str], timeout: float = 300) -> subprocess.CompletedProcess:
    return subprocess.run(args, capture_output=True, text=True, timeout=timeout, check=False)


def dexec(name: str, script: str, user: str = "bench", timeout: float = 300) -> subprocess.CompletedProcess:
    return sh(["docker", "exec", "-u", user, "-w", "/work", name, "bash", "-c", script], timeout=timeout)


def must(proc: subprocess.CompletedProcess, what: str) -> subprocess.CompletedProcess:
    if proc.returncode != 0:
        raise BenchError(f"{what} failed (exit {proc.returncode}): {(proc.stderr or proc.stdout).strip()[-600:]}")
    return proc


def copy_in(name: str, src: Path, dest: str, owner: str = "bench") -> None:
    must(dexec(name, f"mkdir -p {dest}", user="root"), f"mkdir {dest}")
    must(sh(["docker", "cp", f"{src}/.", f"{name}:{dest}"]), f"copy {src.name} to {dest}")
    fix = f"chown -R bench:bench {dest}" if owner == "bench" else f"chmod -R a+rX {dest}"
    must(dexec(name, fix, user="root"), f"permissions on {dest}")


def load_dotenv_auth(path: Path, env) -> list[str]:
    """Fill missing auth variables from a git-ignored `.env` (KEY=VALUE lines, optional
    `export`, optional quotes). Only AUTH_ENV names are read; values are never printed."""
    if not path.is_file():
        return []
    loaded = []
    for line in path.read_text().splitlines():
        key, sep, value = line.strip().removeprefix("export ").partition("=")
        key, value = key.strip(), value.strip().strip("'\"")
        if sep and key in AUTH_ENV and value and not env.get(key):
            env[key] = value
            loaded.append(key)
    return loaded


def auth_vars(env) -> list[str]:
    """The one auth variable to pass in. Under `claude -p` ANTHROPIC_API_KEY beats
    CLAUDE_CODE_OAUTH_TOKEN, so passing both would bill the API key silently; the OAuth
    token wins here when both are set (code.claude.com/docs/en/authentication)."""
    if env.get("CLAUDE_CODE_OAUTH_TOKEN"):
        return ["CLAUDE_CODE_OAUTH_TOKEN"]
    return ["ANTHROPIC_API_KEY"] if env.get("ANTHROPIC_API_KEY") else []


class DockerBox:
    """The grader's view of a container, for grading.grade_dir and grading.check_task."""
    python = "python3"

    def __init__(self, name: str):
        self.name = name

    def path(self, p: str) -> str:
        return p

    def put(self, src: Path, dest: str) -> None:
        copy_in(self.name, src, dest)

    def write(self, dest: str, text: str) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / Path(dest).name).write_text(text)
            copy_in(self.name, Path(tmp), str(Path(dest).parent))

    def reset(self, dirs: list[str]) -> None:
        must(dexec(self.name, "rm -rf " + " ".join(dirs), user="root"), "reset grader dirs")

    def run(self, script: str, timeout: float = 600) -> subprocess.CompletedProcess:
        """Run script in the container under coreutils timeout, so a hang is killed inside the
        container too; exit 124 from timeout is raised as TimeoutExpired, as LocalBox does."""
        wrapped = f"timeout --kill-after=5 {int(timeout)} bash -c {shlex.quote(script)}"
        proc = dexec(self.name, wrapped, timeout=timeout + 30)
        if proc.returncode == 124:
            raise subprocess.TimeoutExpired(script, timeout, proc.stdout, proc.stderr)
        return proc
