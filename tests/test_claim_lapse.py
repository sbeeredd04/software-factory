"""A claim whose lease ran out: still its session's own while nobody took it over, and taken over by any command of another
session that writes (AD-8). Two sessions never both hold a run, also when one took it while the other's verify was at work.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from conftest import CLI, git
from test_land import finish, integration, land, record, settled, start

A = {"CLAUDE_CODE_SESSION_ID": "host-a"}
B = {"CLAUDE_CODE_SESSION_ID": "host-b"}
LATER = {"FACTORY_NOW": "2026-01-01T02:00:00Z"}  # past the default 60-minute lease


def begun(cli, project: Path) -> None:
    integration(cli, project)
    code, data, _ = cli(project, "begin", "t1", "--session", "host-a", "--ask", "Do t1.", env=A)
    assert code == 0, data


def lock(project: Path) -> dict:
    return json.loads((project / ".factory" / "runs" / "t1.lock").read_text(encoding="utf-8"))


def events(project: Path) -> list[str]:
    return [entry["event"] for entry in record(project, "t1")["history"]]


def error(answer: tuple) -> str | None:
    return (answer[1] or {}).get("error", {}).get("code")


def test_a_write_renews_the_sessions_own_claim_that_ran_out(cli, project: Path):
    begun(cli, project)
    code, data, _ = cli(project, "assume", "t1", "--session", "host-a", "--text", "Keep it.", env={**A, **LATER})
    assert code == 0, data
    assert lock(project)["lease_until"] == "2026-01-01T03:00:00Z" and "taken_over" not in events(project)


def test_the_answer_of_the_next_days_session_takes_a_parked_run_over(cli, project: Path):
    begun(cli, project)
    assert cli(project, "run", "advance", "t1", "parked", "--session", "host-a", "--question", "int?", env=A)[0] == 0
    answer = ("run", "advance", "t1", "ground", "--session", "host-b", "--answer", "int")
    assert error(cli(project, *answer, env=B)) == "claimed_by_other"  # live: another session's
    code, data, _ = cli(project, *answer, env={**B, **LATER})
    assert (code, data["phase"], data["claim"]["session"]) == (0, "ground", "host-b"), data
    assert events(project)[-2:] == ["taken_over", "advanced"] and lock(project)["host_session"] == "host-b"
    assert error(cli(project, "assume", "t1", "--session", "host-a", "--text", "x", env={**A, **LATER})) == "claimed_by_other"


def test_an_unattended_session_takes_no_parked_run_from_the_director(cli, project: Path):
    begun(cli, project)
    assert cli(project, "run", "advance", "t1", "parked", "--session", "host-a", "--question", "int?", env=A)[0] == 0
    before = lock(project), record(project, "t1")
    alone = {**B, **LATER, "FACTORY_UNATTENDED": "1"}
    assert error(cli(project, "run", "advance", "t1", "ground", "--session", "host-b", "--answer", "int", env=alone)) == "attended_only"
    assert (lock(project), record(project, "t1")) == before


def test_a_write_takes_nothing_over_in_a_checkout_where_another_session_is_at_work(cli, project: Path):
    """run claim refuses that, and a command that claims on the way must not get around it."""
    begun(cli, project)
    assert cli(project, "begin", "t2", "--session", "host-b", "--ask", "Do t2.", env={**B, **LATER})[0] == 0
    for env in (A, {"CLAUDE_CODE_SESSION_ID": "host-c"}):
        answer = cli(project, "assume", "t1", "--session", env["CLAUDE_CODE_SESSION_ID"], "--text", "x", env={**env, **LATER})
        assert error(answer) == "checkout_in_use", answer
    assert cli(project, "run", "release", "t1", "--session", "host-a", env={**A, **LATER})[0] == 0  # letting go always works


def test_a_release_takes_nothing_over(cli, project: Path):
    begun(cli, project)
    code, data, _ = cli(project, "run", "release", "t1", "--session", "host-b", env={**B, **LATER})
    assert code == 1 and "factory run claim t1 --session host-b" in data["error"]["message"], data
    assert lock(project)["host_session"] == "host-a"


def test_of_many_sessions_that_write_after_the_lease_one_gets_the_run(cli, project: Path):
    begun(cli, project)
    env = {**{k: v for k, v in os.environ.items() if k not in ("CLAUDE_PROJECT_DIR", "FACTORY_UNATTENDED")}, **LATER}
    procs = [subprocess.Popen([sys.executable, str(CLI), "--project", str(project), "assume", "t1", "--session", f"s{n}", "--text", f"pick {n}"],
                              env={**env, "CLAUDE_CODE_SESSION_ID": f"s{n}"}, stdout=subprocess.PIPE, text=True) for n in range(5)]
    said = [json.loads(proc.communicate(timeout=60)[0]) for proc in procs]
    assert sorted(proc.returncode for proc in procs) == [0, 1, 1, 1, 1], said
    assert events(project).count("taken_over") == 1 and events(project).count("assumption") == 1


def meanwhile(project: Path, *steps: str) -> str:
    """A shell line that does steps once, the first time it runs: the lease runs out, or another session claims the run."""
    once = project.parent / "once"
    script = project.parent / "meanwhile.py"
    script.write_text(f"""import json, os, pathlib, subprocess, sys
if pathlib.Path({str(once)!r}).exists():
    sys.exit()
pathlib.Path({str(once)!r}).touch()
lock = pathlib.Path({str(project / '.factory' / 'runs' / 't1.lock')!r})
for step in {steps!r}:
    if step == "lapse":
        lock.write_text(json.dumps({{**json.loads(lock.read_text()), "lease_until": "2025-01-01T00:00:00Z"}}))
    else:
        subprocess.run([sys.executable, {str(CLI)!r}, "--project", {str(project)!r}, "run", "claim", "t1", "--session", step],
                       check=True, stdout=subprocess.DEVNULL)
""", encoding="utf-8")
    return f"{sys.executable} {script}"


def test_verify_records_its_verdict_though_the_lease_ran_out_meanwhile(cli, project: Path):
    integration(cli, project)
    lane = start(cli, project, "t1", f"grep -qx new value.txt || exit 1\n{meanwhile(project, 'lapse')}")
    finish(cli, lane, "t1", {"value.txt": "new\n"})
    assert record(project, "t1")["phase"] == "integrate" and lock(project)["lease_until"] == "2026-01-01T01:00:00Z"


@pytest.mark.parametrize("steps", [("lapse", "other"), ("lapse", "other", "lapse")], ids=["at work", "ran out too"])
def test_verify_records_nothing_on_a_run_that_another_session_took_meanwhile(cli, project: Path, steps: tuple[str, ...]):
    """What it checked may not be what the other session left, also when that one's lease has run out again."""
    integration(cli, project)
    lane = start(cli, project, "t1", f"grep -qx new value.txt || exit 1\n{meanwhile(project, *steps)}")
    (lane / "value.txt").write_text("new\n", encoding="utf-8")
    assert error(cli(lane, "verify", "t1", "--session", "t1", "--timeout", "30")) == "claimed_by_other"
    assert "verdict" not in events(project) and lock(project)["session"] == "other"


def test_a_run_that_another_session_took_while_the_merged_tree_was_checked_does_not_land(cli, project: Path):
    integration(cli, project)
    lane = start(cli, project, "t1", f"grep -qx new value.txt || exit 1\ntest -f .git || {meanwhile(project, 'lapse', 'other')}")
    finish(cli, lane, "t1", {"value.txt": "new\n"})
    tip = git(project, "rev-parse", "HEAD")
    code, data = land(cli, lane, "t1")
    assert (code, data["error"]["code"]) == (1, "claimed_by_other"), data
    assert (git(project, "rev-parse", "HEAD"), settled(project), record(project, "t1")["phase"]) == (tip, True, "integrate")
