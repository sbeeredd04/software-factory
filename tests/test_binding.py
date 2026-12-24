"""A verify verdict is bound to its patch: land refuses a different one (pending director sign-off)."""

from __future__ import annotations

import json
from pathlib import Path

from conftest import git
from test_land import finish, integration, land, record, start


def verified(cli, project: Path, text: str = "new\n") -> Path:
    integration(cli, project)
    lane = start(cli, project, "t1", "grep -q new value.txt")
    finish(cli, lane, "t1", {"value.txt": text}, commit=False)  # verified uncommitted, value.txt untracked
    return lane


def commit(lane: Path, message: str = "feat: t1") -> None:
    git(lane, "add", "-A")
    git(lane, "commit", "-q", "-m", message)


def test_the_verified_patch_lands_and_the_record_keeps_its_binding(cli, project: Path):
    lane = verified(cli, project)
    commit(lane)
    code, data = land(cli, lane, "t1")
    assert code == 0 and data["landed"] is True, data
    history = record(project, "t1")["history"]
    bound = [e["detail"]["binding"] for e in history if e["event"] == "verdict"][-1]
    landed = [e["detail"]["binding"] for e in history if e["event"] == "landed"][-1]
    assert len(bound["patch_id"]) == 40 and len(bound["diff_sha256"]) == 64
    assert (landed["patch_id"], landed["diff_sha256"]) == (bound["patch_id"], bound["diff_sha256"])


def test_an_edit_after_verify_is_refused(cli, project: Path):
    lane = verified(cli, project)
    (lane / "value.txt").write_text("new\nmore\n", encoding="utf-8")
    commit(lane)
    code, data = land(cli, lane, "t1")
    assert code == 1 and data["error"]["code"] == "patch_changed", data


def test_a_reworded_commit_of_the_same_patch_lands(cli, project: Path):
    lane = verified(cli, project)
    commit(lane, "feat: first words")
    git(lane, "commit", "-q", "--amend", "-m", "feat: other words")
    code, data = land(cli, lane, "t1")
    assert code == 0 and data["landed"] is True, data


def test_a_whitespace_edit_patch_id_ignores_is_still_refused(cli, project: Path):
    lane = verified(cli, project, "if x:\n    new\n")
    (lane / "value.txt").write_text("if x:\nnew\n", encoding="utf-8")
    commit(lane)
    code, data = land(cli, lane, "t1")
    assert code == 1 and data["error"]["code"] == "patch_changed", data
    message = data["error"]["message"]
    assert "same patch-id" in message and "verified diff sha256" in message, message


def test_a_pass_with_no_binding_is_refused(cli, project: Path):
    lane = verified(cli, project)
    commit(lane)
    path = project / ".factory" / "runs" / "t1.json"
    doc = json.loads(path.read_text(encoding="utf-8"))
    for entry in doc["history"]:
        if entry["event"] == "verdict":
            entry["detail"].pop("binding", None)
    path.write_text(json.dumps(doc), encoding="utf-8")
    code, data = land(cli, lane, "t1")
    assert code == 1 and data["error"]["code"] == "unbound_verdict", data


def test_a_non_lane_seal_refuses_an_edit_after_verify(cli, project: Path):
    from test_lean import DISCRIMINATING, SESSION, TICKET, begin, example, setup_committed
    setup_committed(cli, project)
    assert begin(cli, project)[0] == 0
    example(project, DISCRIMINATING)
    assert cli(project, "freeze", TICKET)[0] == 0
    (project / "value.txt").write_text("new\n", encoding="utf-8")
    code, data, _ = cli(project, "verify", TICKET, "--session", SESSION, "--timeout", "30")
    assert code == 0 and data["verdict"] == "pass", data
    (project / "value.txt").write_text("new\nmore\n", encoding="utf-8")
    code, data, _ = cli(project, "seal", TICKET, "--session", SESSION)
    assert code == 1 and data["error"]["code"] == "patch_changed", data
    (project / "value.txt").write_text("new\n", encoding="utf-8")
    git(project, "add", "value.txt")
    git(project, "commit", "-q", "-m", "feat: the value")  # seal reports what the branch's commits hold
    code, data, _ = cli(project, "seal", TICKET, "--session", SESSION)
    assert code == 0 and data["phase"] == "done", data
