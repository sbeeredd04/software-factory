"""One checkout, one working Claude Code session (live test i6).

Two concurrent unattended sessions both ran factory begin in the main checkout: each begin
switched the one HEAD, so one session's commit landed on the other's branch and a verdict bound
an empty diff. The kernel now refuses a second session's begin or claim in a checkout where
another session's run is at work, before any branch switch, and names the command that gives
the ticket its own lane beside the main checkout.
"""

from __future__ import annotations

import re
import subprocess
from pathlib import Path

from conftest import git
from test_land import integration

A = {"CLAUDE_CODE_SESSION_ID": "host-a"}
B = {"CLAUDE_CODE_SESSION_ID": "host-b"}
LATER = {"FACTORY_NOW": "2026-01-01T02:00:00Z"}  # past the default 60-minute lease


def begin(cli, where: Path, ticket: str, env: dict) -> tuple[int, dict]:
    code, data, _ = cli(where, "begin", ticket, "--session", ticket, "--ask", f"Fix {ticket}.", env=env)
    return code, data


def branch(where: Path) -> str:
    return git(where, "rev-parse", "--abbrev-ref", "HEAD")


def busy(cli, project: Path) -> None:
    integration(cli, project)
    code, data = begin(cli, project, "t1", A)
    assert code == 0, data
    assert branch(project) == "factory/t1"


def test_a_second_session_cannot_begin_where_another_session_works(cli, project):
    busy(cli, project)
    code, data = begin(cli, project, "t2", B)
    assert (code, data["error"]["code"]) == (1, "checkout_in_use"), data
    assert branch(project) == "factory/t1"  # refused before any switch
    assert not (project / ".factory" / "runs" / "t2.lock").exists()


def test_a_second_session_cannot_claim_where_another_session_works(cli, project):
    busy(cli, project)
    code, data, _ = cli(project, "run", "create", "t2", "--branch", "feat/t2", "--base-sha", "abc123")
    assert code == 0, data
    code, data, _ = cli(project, "run", "claim", "t2", "--session", "t2", env=B)
    assert (code, data["error"]["code"]) == (1, "checkout_in_use"), data


def test_the_refusal_names_a_lane_beside_the_checkout_where_begin_works(cli, project):
    busy(cli, project)
    _, data = begin(cli, project, "t2", B)
    command = re.search(r"`(git -C [^`]+)`", data["error"]["message"]).group(1)
    subprocess.run(command, shell=True, check=True, capture_output=True)
    lane = project.parent / f"{project.name}.lanes" / "t2"
    assert lane.is_dir() and project.resolve() not in lane.resolve().parents
    code, data = begin(cli, lane, "t2", B)
    assert code == 0 and data["branch"] == "factory/t2", data
    assert branch(project) == "factory/t1"


def test_one_session_may_hold_two_tickets_in_one_checkout(cli, project):
    busy(cli, project)
    code, data = begin(cli, project, "t2", A)
    assert code == 0, data


def test_a_parked_run_does_not_hold_the_checkout(cli, project):
    busy(cli, project)
    code, data, _ = cli(project, "run", "advance", "t1", "parked", "--session", "t1", "--question", "q", env=A)
    assert code == 0, data
    code, data = begin(cli, project, "t2", B)
    assert code == 0, data


def test_an_expired_claim_does_not_hold_the_checkout(cli, project):
    busy(cli, project)
    code, data = begin(cli, project, "t2", {**B, **LATER})
    assert code == 0, data
