"""Tests for usage-limit pauses in the backlog harness (bench/backlog/backlog_pause.py, the session loop
and run_backlog.session_agent). No Docker and no model: the runner is a fake, the clock and sleep are
fake, and grading runs on this machine (LocalBox) as in test_backlog_harness.py.
"""
from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest

import backlog_fixtures as FX
import backlog_layout as L
import backlog_pause as P
import backlog_session as S
from grading import LocalBox

GIT = ["git", "-c", "user.name=bench", "-c", "user.email=bench@example.invalid"]
# The final message of a real limit stop, verbatim (bench/results/20261211T154418Z).
SEVEN = "You've hit your 5-hour limit · resets 7pm (UTC)"
MIDNIGHT = "You've hit your 5-hour limit · resets 12am (UTC)"
NO_TIME = "usage limit reached"
AT_6PM = 1797012000.0  # 2026-12-11T18:00:00Z
AT_7PM = AT_6PM + 3600


@pytest.fixture
def b0(tmp_path):
    return FX.backlog(tmp_path / "set")


class Clock:
    def __init__(self, start: float) -> None:
        self.t, self.slept = start, []

    def now(self) -> float:
        return self.t

    def sleep(self, seconds: float) -> None:
        self.slept.append(seconds)
        self.t += seconds


def _pauser(clock: Clock, hours: float = 24.0) -> P.Pauser:
    return P.Pauser(hours * 3600.0, clock=clock.now, sleep=clock.sleep)


def _limited(text: str = SEVEN, api_error: str | None = "usage_limit_reached") -> dict:
    """A limit stop as run_agent and limit_evidence return it: exit 1, is_error, a 429 result."""
    return {"exit_code": 1, "subtype": "success", "is_error": True, "cost_usd": 0.18, "num_turns": 13,
            "wall_seconds": 42.6, "escalated": False, "models": ["m"], "result_tail": text,
            **({"api_error": api_error} if api_error else {})}


def _ran(cost: float = 1.0) -> dict:
    return {"exit_code": 0, "subtype": "success", "is_error": False, "cost_usd": cost, "num_turns": 5,
            "wall_seconds": 600.0, "escalated": False, "models": ["m"]}


def _box(b0: Path, tmp_path: Path) -> tuple[LocalBox, Path]:
    box = LocalBox(tmp_path / "box")
    box.put(L.stage_agent_repo(b0, tmp_path / "staged"), "/work")
    work = Path(box.path("/work"))
    subprocess.run(["git", "init", "-q", "-b", "main"], cwd=work, check=True)
    _commit(work, "base")
    return box, work


def _commit(work: Path, subject: str) -> None:
    subprocess.run(["git", "add", "-A"], cwd=work, check=True)
    subprocess.run([*GIT, "commit", "-qm", subject], cwd=work, check=True)


def test_limit_message_reads_a_limit_stop_and_ignores_lookalikes():
    got = [P.limit_message(r) for r in (
        _limited(),
        _limited(NO_TIME, api_error=None),
        {"exit_code": 1, "is_error": None, "stderr_tail": "error: " + NO_TIME + "\n"},
        {"exit_code": 0, "is_error": False, "subtype": "success", "result_tail": "what hit your customer."},
        {"exit_code": 1, "is_error": True, "subtype": "error_max_turns", "result_tail": "the usage limit page"},
        {"exit_code": 1, "is_error": True, "subtype": "success", "result_tail": "loan limit reached"},
    )]
    assert got == [SEVEN, NO_TIME, "error: " + NO_TIME, None, None, None]


def test_reset_is_the_next_stated_time_and_a_just_passed_one_is_today():
    got = (P.reset_at(SEVEN, AT_6PM), P.reset_at(MIDNIGHT, AT_7PM + 60), P.reset_at(SEVEN, AT_7PM + 1800),
           P.reset_at(SEVEN, AT_7PM + 7200), P.reset_at("resets 7:30pm (America/New_York)", AT_6PM))
    assert got == (AT_7PM, AT_7PM + 5 * 3600, AT_7PM, AT_7PM + 86400, AT_7PM + 5.5 * 3600)


def test_an_unreadable_reset_is_none():
    texts = ("You've hit your limit", "resets 7pm", "resets 7pm (Mars/Olympus)", "resets 13pm (UTC)",
             "resets Monday 7pm (UTC)")
    assert [P.reset_at(t, AT_6PM) for t in texts] == [None] * 5


def test_pause_waits_for_the_reset_plus_two_minutes_else_polls():
    clock = Clock(AT_6PM)
    pauser = _pauser(clock)
    got = [pauser.pause(1, _limited(), SEVEN, 0.0), pauser.pause(1, _limited(), NO_TIME, 3720.0),
           pauser.pause(1, _limited(), SEVEN, 4320.0)]  # 19:12, the stated 7pm has passed: poll
    assert clock.slept == [3720.0, 600.0, 600.0]
    assert [(p["resets_at"], p["polling"], p["void"]) for p in got] == [
        ("2026-12-11T19:00:00Z", False, False), (None, True, False), ("2026-12-11T19:00:00Z", True, False)]


def test_a_limited_session_is_not_counted_and_the_trial_resumes(b0, tmp_path):
    box, work = _box(b0, tmp_path)
    clock, calls, snaps = Clock(AT_6PM), [], []

    def agent(k, usd_left, wall_left):
        calls.append((k, usd_left))
        if len(calls) == 1:
            (work / "calc.py").write_text(FX.T01)
            (work / "claimed_done.json").write_text('["T01"]')
            _commit(work, "T01: mul")
            return _ran()
        if len(calls) == 2:
            return _limited()
        (work / "calc.py").write_text(FX.T03)
        _commit(work, "T02: absolute product")
        (work / "claimed_done.json").write_text('["T01", "T02", "T03"]')
        return _ran()

    row = S.run_backlog(box, b0, agent, S.Caps(), "/work", snaps.append, _pauser(clock))
    got = (calls, snaps, clock.slept, row["stop_reason"], row["sessions_run"], [s["session"] for s in row["sessions"]],
           row["cost_usd"], row["void"], row["valid"], row["pause_count"], row["pause_seconds"])
    assert got == ([(1, 60.0), (2, 59.0), (2, 59.0)], [1, 2], [3720.0], "all_claimed", 2, [1, 2], 2.0, False, True,
                   1, 3720.0)
    pause = row["pauses"][0]
    assert {k: pause[k] for k in ("session", "message", "resets_at", "seconds", "void", "cost_usd", "num_turns")} == {
        "session": 2, "message": SEVEN, "resets_at": "2026-12-11T19:00:00Z", "seconds": 3720.0, "void": False,
        "cost_usd": 0.18, "num_turns": 13}


def test_polling_runs_the_session_once_the_limit_lifts(b0, tmp_path):
    box, _ = _box(b0, tmp_path)
    clock, calls = Clock(AT_6PM), []

    def agent(k, usd_left, wall_left):
        calls.append(k)
        return _limited(NO_TIME, api_error=None) if len(calls) < 3 else _ran()

    row = S.run_backlog(box, b0, agent, S.Caps(max_sessions=1), "/work", pauser=_pauser(clock))
    assert (calls, clock.slept, row["stop_reason"], row["sessions_run"], row["pause_count"], row["pause_seconds"]) == (
        [1, 1, 1], [600.0, 600.0], "session_cap", 1, 2, 1200.0)


def test_a_reset_past_the_allowance_voids_the_trial_without_waiting(b0, tmp_path):
    box, _ = _box(b0, tmp_path)
    clock = Clock(AT_6PM)
    row = S.run_backlog(box, b0, lambda k, u, w: _limited(), S.Caps(), "/work", pauser=_pauser(clock, hours=1.0))
    got = (clock.slept, row["stop_reason"], row["void"], row["valid"], row["sessions_run"], row["pause_count"],
           row["pause_seconds"], row["pauses"][0]["void"], row["cost_usd"])
    assert got == ([], "usage_limit", True, False, 0, 1, 0.0, True, 0)


def test_polls_past_the_allowance_void_the_trial(b0, tmp_path):
    box, _ = _box(b0, tmp_path)
    clock = Clock(AT_6PM)
    limited = lambda k, u, w: _limited(NO_TIME, api_error=None)  # noqa: E731
    row = S.run_backlog(box, b0, limited, S.Caps(), "/work", pauser=_pauser(clock, hours=0.25))
    assert (clock.slept, row["stop_reason"], row["void"], row["pause_count"], row["pause_seconds"]) == (
        [600.0, 300.0], "usage_limit", True, 3, 900.0)


def test_session_agent_names_retries_and_reads_the_limit_off_disk(tmp_path):
    import run_backlog as RB
    opts = RB.parse_args(["--backlog", str(tmp_path)])
    first, later = RB.prompts(tmp_path)
    raw = tmp_path / "raw"
    raw.mkdir()
    stdouts = [json.dumps({"type": "result", "subtype": "success", "is_error": True,
                           "api_error": "usage_limit_reached", "result": SEVEN}),
               "error: " + NO_TIME + "\n",
               json.dumps({"type": "result", "subtype": "success", "is_error": False, "result": "done"})]
    calls = []

    def fake_run_agent(name, arm, backlog, per, raw_dir, label, prompt):
        stdout = stdouts[len(calls)]
        calls.append((label, prompt.name))
        (raw_dir / f"{label}.json").write_text(stdout)
        (raw_dir / f"{label}.stderr.txt").write_text("")
        failed = "done" not in stdout
        return {"exit_code": int(failed), "is_error": failed or None, "subtype": None, "_reply": "", "_asked": []}

    agent = RB.session_agent(fake_run_agent, "c", "baseline", tmp_path, opts, raw, "t", first, later)
    ran = [agent(1, 60.0, 21600.0), agent(1, 60.0, 21600.0), agent(1, 60.0, 21600.0)]
    assert (opts.max_pause_hours, calls) == (24.0, [("t-s1", "first.md"), ("t-s1-try2", "continue.md"),
                                                    ("t-s1-try3", "continue.md")])
    assert [P.limit_message(r) for r in ran] == ["usage_limit_reached", "error: " + NO_TIME, None]
