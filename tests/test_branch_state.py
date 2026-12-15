"""Run state does not depend on the checked-out branch (Phase A finding d).

Run records and claims are ignored by git and live only in the main checkout's .factory/, and a
run begun on another run's branch gets its own branch cut from the integration branch.
"""

from __future__ import annotations

from pathlib import Path

from conftest import git
from test_land import integration, record

HOST = {"CLAUDE_CODE_SESSION_ID": "h1"}


def fast_lane(cli, project: Path, ticket: str) -> dict:
    code, data, _ = cli(project, "begin", ticket, "--session", "h1", "--ask", f"Do {ticket}.", env=HOST)
    assert code == 0, data
    return data


def test_run_records_are_ignored_and_survive_a_branch_switch(cli, project):
    integration(cli, project)
    fast_lane(cli, project, "t1")
    before = record(project, "t1")
    assert git(project, "check-ignore", ".factory/runs/t1.json") == ".factory/runs/t1.json"
    git(project, "switch", "-q", "dev")
    assert record(project, "t1") == before
    assert git(project, "status", "--porcelain", "--ignored=no", ".factory/runs") == ""


def test_a_run_begun_on_another_runs_branch_gets_its_own_branch_from_the_integration_tip(cli, project):
    integration(cli, project)
    dev = git(project, "rev-parse", "dev")
    fast_lane(cli, project, "t1")
    (project / "a.txt").write_text("t1\n", encoding="utf-8")
    git(project, "commit", "-qam", "t1 work")
    fast_lane(cli, project, "t2")
    assert git(project, "branch", "--show-current") == "factory/t2"
    assert record(project, "t2")["branch"] == "factory/t2"
    assert record(project, "t2")["base_sha"] == dev
    assert git(project, "rev-parse", "HEAD") == dev


def test_setup_untracks_run_records_an_older_install_committed(cli, project):
    integration(cli, project)
    runs = project / ".factory" / "runs"
    (runs / "t9.json").write_text("{}\n", encoding="utf-8")
    git(project, "add", "-f", ".factory/runs/t9.json")
    git(project, "commit", "-qm", "old install tracked a record")
    code, data, _ = cli(project, "setup")
    assert code == 0, data
    assert git(project, "ls-files", ".factory/runs") == ""
    assert (runs / "t9.json").is_file()
