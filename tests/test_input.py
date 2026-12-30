"""What the kernel is given: arguments and standard input that are not text, and a standard input that is closed."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from conftest import CLI

APPEND = ("intent", "append", "--type", "decision", "--source", "prompt")


def run(project: Path, *args: str | bytes, stdin: bytes | None = b"", locale: str | None = None) -> tuple[int, dict | None, str]:
    """The CLI with raw bytes as arguments or on standard input; stdin=None closes it, as `<&-` does."""
    env = {key: value for key, value in os.environ.items()
           if key not in ("CLAUDE_PROJECT_DIR", "CLAUDE_CODE_SESSION_ID", "FACTORY_UNATTENDED")}
    env.update({"LC_ALL": locale} if locale else {})
    closed = {"stdin": subprocess.DEVNULL, "preexec_fn": lambda: os.close(0)} if stdin is None else {"input": stdin}
    proc = subprocess.run([sys.executable, str(CLI), "--project", str(project), *args], capture_output=True, env=env,
                          cwd=project, **closed)
    out = proc.stdout.decode("utf-8")
    return proc.returncode, json.loads(out) if out.strip() else None, proc.stderr.decode("utf-8")


def test_an_argument_that_is_not_utf8_is_refused_before_anything_is_written(cli, project: Path):
    """The ask went into ticket.md as far as its folder, then the command ended in an internal error."""
    assert cli(project, "setup")[0] == 0
    code, data, _ = run(project, "begin", "t1", "--session", "s", "--ask", b"Fix \xff add")
    assert (code, data["error"]["code"]) == (1, "invalid_text"), data
    assert not (project / ".factory" / "tickets" / "t1").exists()


@pytest.mark.parametrize("locale", [None, "C"])
@pytest.mark.parametrize("command", [APPEND, ("assume", "t1", "--session", "s"), ("strike", "t1", "1", "--session", "s")])
def test_standard_input_that_is_not_utf8_is_refused(cli, project: Path, command: tuple[str, ...], locale: str | None):
    """In the C locale Python hands such bytes on instead of refusing them, so the reader checks what it read."""
    assert cli(project, "setup")[0] == 0
    code, data, _ = run(project, *command, stdin=b"never \xff round\n", locale=locale)
    assert (code, data["error"]["code"]) == (1, "invalid_text"), data


def test_text_in_another_script_is_read_in_any_locale(cli, project: Path):
    assert cli(project, "setup")[0] == 0
    code, data, _ = run(project, *APPEND, stdin="四捨五入しない\n".encode(), locale="C")
    assert code == 0, data


def test_a_closed_standard_input_gives_no_words(cli, project: Path):
    """As at a terminal: the command says that it got no text, and does not end in a traceback."""
    assert cli(project, "setup")[0] == 0
    code, data, err = run(project, *APPEND, stdin=None)
    assert (code, data["error"]["code"], err) == (1, "invalid_text", ""), (data, err)


@pytest.mark.parametrize("hook", [("status", "--hook"), ("stop",), ("checkpoint", "--hook"), ("guard",)])
@pytest.mark.parametrize("stdin", [None, b"\xff\xfe"])
def test_a_hook_never_fails_on_its_input(cli, project: Path, hook: tuple[str, ...], stdin: bytes | None):
    """Closed or not text, the event counts as empty: the hook answers as it does for no event."""
    assert cli(project, "setup")[0] == 0
    code, _, err = run(project, *hook, stdin=stdin)
    assert code == 0 and "Traceback" not in err, err
