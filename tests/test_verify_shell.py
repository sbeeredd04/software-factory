"""One command of verify or freeze: what it started is gone when it ends, and one that is stopped may clean up first."""

from __future__ import annotations

import os
import time
from pathlib import Path

from factory_cli import verify_shell


def _alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    return True


def test_what_a_command_left_running_is_stopped_when_it_ends(tmp_path: Path):
    """A server that an example started and did not stop would answer the next run with the old code."""
    outcome = verify_shell.run_once("sleep 30 > /dev/null 2>&1 & echo $! > pid; exit 3", tmp_path, 10)
    assert outcome["code"] == 3
    time.sleep(0.2)
    assert not _alive(int((tmp_path / "pid").read_text()))


def test_a_command_that_runs_out_of_time_is_interrupted_before_it_is_killed(tmp_path: Path):
    """A test runner undoes on an interrupt what its tests set up; a kill leaves it in the tree."""
    wait = "import time\ntry:\n    time.sleep(30)\nexcept KeyboardInterrupt:\n    open('undone', 'w').close()\n"
    (tmp_path / "wait.py").write_text(wait)
    outcome = verify_shell.run_once("python3 wait.py", tmp_path, 1)
    assert outcome["result"] == "error" and (tmp_path / "undone").is_file()


def test_a_command_that_ignores_the_interrupt_is_killed(tmp_path: Path, monkeypatch):
    monkeypatch.setattr(verify_shell, "GRACE", 1)
    started = time.monotonic()
    outcome = verify_shell.run_once("trap '' INT; echo $$ > pid; sleep 30", tmp_path, 1)
    assert outcome["result"] == "error" and time.monotonic() - started < 10
    assert not _alive(int((tmp_path / "pid").read_text()))


def test_a_recorded_check_with_a_pipe_is_as_red_as_its_reddest_program(tmp_path: Path):
    """An example's run line keeps the shell's own rule: there a pipe into grep -q is common, and it may end the writer early."""
    assert verify_shell.run_check("exit 3 | cat", tmp_path, 10)["code"] == 3
    assert verify_shell.run_check("true | cat", tmp_path, 10)["code"] == 0
    assert verify_shell.run_shell("exit 3 | cat", tmp_path, 10)["code"] == 0


def test_background_verifier_keeps_its_signal_policy_but_the_command_can_clean_up(tmp_path):
    import signal

    (tmp_path / "cleanup.py").write_text(
        "import pathlib, time\ntry:\n    time.sleep(30)\n"
        "except KeyboardInterrupt:\n    pathlib.Path('released').touch()\n")
    previous = signal.signal(signal.SIGINT, signal.SIG_IGN)
    try:
        outcome = verify_shell.run_once("python3 cleanup.py", tmp_path, 1)
        assert signal.getsignal(signal.SIGINT) == signal.SIG_IGN
        assert outcome["result"] == "error" and (tmp_path / "released").exists()
    finally:
        signal.signal(signal.SIGINT, previous)


def test_preserve_the_end_of_failed_output_and_keep_other_summaries_unchanged(tmp_path: Path):
    cause = "ValueError: missing number"
    raw = "Starting\n" * 15 + cause + "\n" + "    at run (file.js:4:9)\n" * 15
    summary = verify_shell.clip(raw)
    assert cause not in summary
    for code in (0, 1):
        result = verify_shell.run_once(f"printf '%s' '{raw}'; exit {code}", tmp_path, 10)
        assert result["output"] == raw and result["code"] == code
        detail = result["detail"]
        assert len(detail) == 240 and detail.endswith(summary[-155:])
        assert (cause in detail) == bool(code)
        if not code:
            assert detail == summary
