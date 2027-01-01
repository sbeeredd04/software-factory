"""Lanes share one factory state (ARCHITECTURE.md AD-4, AD-5, AD-8; approved by the director, 2026-12-13).

A linked worktree reads and writes runs, claims, tickets and features through the main
checkout's .factory/, while git, tests and examples run in the lane itself.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from conftest import CLI, PLUGIN, git
from factory_cli import fair_base
from factory_cli.common import Context, state_home

TICKET, SESSION = "t1", "lane-a"
ASK = "Make value.txt say new."
EXAMPLE = """# run: sh .factory/tickets/t1/examples/accept-value.sh
grep -qx new value.txt
"""


def setup_main(cli, project: Path) -> None:
    code, data, _ = cli(project, "setup")
    assert code == 0, data
    git(project, "add", "-A")
    git(project, "commit", "-q", "-m", "factory setup")


def add_lane(project: Path, name: str, branch: str, start: str = "main") -> Path:
    lane = project.parent / name
    git(project, "worktree", "add", "-q", "-b", branch, str(lane), start)
    return lane


@pytest.fixture
def lanes(cli, project: Path) -> tuple[Path, Path]:
    setup_main(cli, project)
    return add_lane(project, "lane-a", f"factory/{TICKET}"), add_lane(project, "lane-b", "factory/t2")


def frozen_example(cli, project: Path, lane: Path) -> Path:
    path = project / ".factory" / "tickets" / TICKET / "examples" / "accept-value.sh"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(EXAMPLE, encoding="utf-8")
    (path.parent / "NO_REJECT.md").write_text("Nothing to refuse.\n", encoding="utf-8")
    code, data, _ = cli(lane, "freeze", TICKET)
    assert code == 0, data
    return path


def test_state_home_is_the_main_worktree_for_a_lane_only(lanes, project: Path, tmp_path: Path):
    lane_a, _ = lanes
    assert state_home(project) == project
    assert state_home(lane_a) == project.resolve()
    plain = tmp_path / "plain"
    plain.mkdir()
    assert state_home(plain) == plain


def test_a_lane_keeps_its_own_state_when_the_main_worktree_has_none(project: Path):
    lane = add_lane(project, "lone", "feat/lone")
    assert state_home(lane) == lane


def test_runs_made_in_a_worktree_stay_when_the_main_worktree_is_set_up_later(cli, project: Path):
    """The set-up commit, merged into the main checkout, gave that one a .factory/ and hid the worktree's runs, the open one too."""
    lone = add_lane(project, "lone", "feat/lone")
    setup_main(cli, lone)
    assert cli(lone, "begin", TICKET, "--session", "s", "--ask", "Fix: the value is 1")[0] == 0
    git(project, "merge", "-q", "feat/lone")
    assert (project / ".factory").is_dir() and state_home(lone) == lone
    assert [run["ticket"] for run in cli(lone, "run", "list")[1]["runs"]] == [TICKET]
    code, data, _ = cli(project, "begin", "t2", "--session", "s2", "--ask", "Fix: the value is 2")
    assert code == 0, data
    assert state_home(lone) == lone  # a first run in the main checkout does not hide them either
    assert cli(lone, "run", "show", TICKET)[1]["phase"] == "build"


def test_a_lane_whose_branch_carries_run_records_still_shares_the_main_state(lanes, project: Path):
    """A project set up by an older version may track its records: a lane gets them with its branch and made none."""
    lane_a, _ = lanes
    record = lane_a / ".factory" / "runs" / "old.json"
    record.parent.mkdir(parents=True, exist_ok=True)
    record.write_text("{}\n", encoding="utf-8")
    git(lane_a, "add", "-f", ".factory/runs/old.json")
    git(lane_a, "commit", "-q", "-m", "an older record")
    assert state_home(lane_a) == project.resolve()


def test_switching_in_a_lane_keeps_the_main_checkouts_grants(cli, project):
    setup_main(cli, project)
    old = git(project, "rev-parse", "HEAD")
    grants = project / ".factory/authority.toml"
    grants.write_text("[authority]\nstatus_writeback = false\n")
    git(project, "add", "-f", ".factory/authority.toml")
    git(project, "commit", "-qm", "Record the current decision")
    lane = add_lane(project, "desk", "desk")
    code, data, _ = cli(lane, "begin", TICKET, "--session", SESSION, "--ask", ASK,
                        "--branch", "route", "--base-sha", old)
    assert code == 0 and git(lane, "rev-parse", "HEAD") == old, data
    assert state_home(lane) == project.resolve() and "false" in grants.read_text()


def test_a_run_begun_in_a_lane_is_seen_and_held_everywhere(cli, lanes, project: Path):
    lane_a, lane_b = lanes
    code, data, _ = cli(lane_a, "begin", TICKET, "--session", SESSION, "--ask", ASK)
    assert code == 0, data
    assert (project / ".factory" / "runs" / f"{TICKET}.json").is_file()
    assert not (lane_a / ".factory" / "runs" / f"{TICKET}.json").exists()
    assert git(lane_a, "branch", "--show-current") == f"factory/{TICKET}"
    assert git(project, "branch", "--show-current") == "main"
    for where in (project, lane_b):
        assert [r["ticket"] for r in cli(where, "run", "list")[1]["runs"]] == [TICKET]
        code, data, _ = cli(where, "next", "--session", "lane-b")
        assert data["ticket"] is None and "claimed by other live sessions" in data["reason"]
    code, data, _ = cli(lane_b, "run", "create", TICKET, "--branch", "x", "--base-sha", "HEAD")
    assert code == 1 and data["error"]["code"] == "exists"
    code, data, _ = cli(lane_b, "run", "claim", TICKET, "--session", "lane-b")
    assert code == 1 and data["error"]["code"] == "claimed_by_other"
    code, data, _ = cli(project, "run", "release", TICKET, "--session", SESSION)  # a write from the main checkout
    assert code == 0, data
    for where in (lane_a, lane_b):  # is what every lane reads
        assert cli(where, "run", "show", TICKET)[1]["history"][-1]["event"] == "released"
    assert cli(lane_b, "run", "claim", TICKET, "--session", "lane-b")[0] == 0  # and a lane's write is the main's
    assert json.loads((project / ".factory" / "runs" / f"{TICKET}.lock").read_text())["session"] == "lane-b"


def _spawn(where: Path, *args: str) -> subprocess.Popen:
    env = {**os.environ, "FACTORY_NOW": "2026-01-01T00:00:00Z"}
    env.pop("CLAUDE_PROJECT_DIR", None)
    return subprocess.Popen([sys.executable, str(CLI), "--project", str(where), *args],
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=env, cwd=where)


def _race(procs: list[subprocess.Popen]) -> list[dict]:
    return [json.loads(proc.communicate(timeout=60)[0]) for proc in procs]


def test_two_lanes_racing_never_both_create_or_claim_one_ticket(lanes, project: Path):
    lane_a, lane_b = lanes
    sha = git(project, "rev-parse", "HEAD")
    places = [lane_a, lane_b, project] * 3
    created = _race([_spawn(where, "run", "create", "t9", "--branch", "b", "--base-sha", sha) for where in places])
    assert sum("error" not in doc for doc in created) == 1
    assert {doc["error"]["code"] for doc in created if "error" in doc} == {"exists"}
    claimed = _race([_spawn(where, "run", "claim", "t9", "--session", f"s{i}") for i, where in enumerate(places)])
    winners = [doc for doc in claimed if "error" not in doc]
    assert len(winners) == 1
    assert {doc["error"]["code"] for doc in claimed if "error" in doc} == {"claimed_by_other"}
    lock = json.loads((project / ".factory" / "runs" / "t9.lock").read_text())
    assert lock["session"] == winners[0]["claim"]["session"]


def test_verify_in_a_lane_runs_the_shared_frozen_example_and_leaves_no_copy(cli, lanes, project: Path):
    lane_a, _ = lanes
    assert cli(lane_a, "begin", TICKET, "--session", SESSION, "--ask", ASK)[0] == 0
    frozen_example(cli, project, lane_a)
    (lane_a / "value.txt").write_text("new\n", encoding="utf-8")
    code, data, _ = cli(lane_a, "verify", TICKET, "--session", SESSION, "--timeout", "30")
    assert code == 0, data
    assert data["verdict"] == "pass", data["evidence"]
    names = {item["check"]: item["result"] for item in data["evidence"]}
    assert names[".factory/tickets/t1/examples/accept-value.sh"] == "pass"
    assert not (lane_a / ".factory" / "tickets" / TICKET).exists()
    assert not (project / "value.txt").exists()
    record = json.loads((project / ".factory" / "runs" / f"{TICKET}.json").read_text())
    assert record["phase"] == "integrate"


def test_a_stale_lane_copy_of_a_frozen_example_is_refused(cli, lanes, project: Path):
    lane_a, _ = lanes
    assert cli(lane_a, "begin", TICKET, "--session", SESSION, "--ask", ASK)[0] == 0
    frozen_example(cli, project, lane_a)
    stale = lane_a / ".factory" / "tickets" / TICKET / "examples" / "accept-value.sh"
    stale.parent.mkdir(parents=True)
    stale.write_text("# run: true\nexit 0\n", encoding="utf-8")
    (lane_a / "value.txt").write_text("new\n", encoding="utf-8")
    code, data, _ = cli(lane_a, "verify", TICKET, "--session", SESSION, "--timeout", "30")
    assert code == 1 and data["error"]["code"] == "lane_copy_differs"


def test_each_lane_keeps_its_own_base_revert_journal(lanes, project: Path):
    lane_a, lane_b = lanes
    main_ctx = Context(project=project, plugin_root=PLUGIN, home=project)
    ctx_a = Context(project=lane_a, plugin_root=PLUGIN, home=project)
    ctx_b = Context(project=lane_b, plugin_root=PLUGIN, home=project)
    assert fair_base.journal_dir(ctx_a) == lane_a / ".factory" / "cache" / "base-revert"
    held = fair_base.journal_dir(ctx_a)
    held.mkdir(parents=True)
    manifest = {"schema": 1, "ticket": TICKET, "sha": "x", "pid": os.getppid(), "paths": [], "made_dirs": []}
    (held / fair_base.MANIFEST).write_text(json.dumps(manifest), encoding="utf-8")
    assert fair_base.recover(ctx_b) is None and fair_base.recover(main_ctx) is None
    assert held.is_dir()


def _guard(cli, lane: Path, event: dict) -> dict | None:
    return cli(lane, "guard", stdin=json.dumps({"cwd": str(lane), **event}))[1]


@pytest.mark.parametrize("target", [
    "main/.factory/runs/t1.json", "lane/.factory/runs/t1.json", "lane/.factory/tickets/t1/examples/accept-value.sh",
])
def test_the_guard_in_a_lane_protects_shared_and_lane_state(cli, lanes, project: Path, target: str):
    lane_a, _ = lanes
    assert cli(lane_a, "begin", TICKET, "--session", SESSION, "--ask", ASK)[0] == 0
    frozen_example(cli, project, lane_a)
    root, rel = target.split("/", 1)
    path = (project if root == "main" else lane_a) / rel
    data = _guard(cli, lane_a, {"tool_name": "Write", "tool_input": {"file_path": str(path), "content": "x"}})
    assert data is not None and data["hookSpecificOutput"]["permissionDecision"] == "deny"


def test_doctor_in_a_lane_reports_on_the_shared_state(cli, lanes):
    lane_a, _ = lanes
    code, data, _ = cli(lane_a, "doctor")
    assert code == 0, data
    assert data["healthy"] is True
