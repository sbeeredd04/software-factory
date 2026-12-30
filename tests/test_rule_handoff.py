"""A lane may land only under the principle checks that judged its pass."""

from pathlib import Path

import pytest

from conftest import git
from test_land import TIMEOUT, finish, land, results, settled, start
from test_principle_checks import break_patch, ready

PRINT = r"print\("
PYTHON = ("*.py", "*.pyi")


def prove(cli, project, pid, patch, pattern, scope, proven=True):
    globs = [arg for glob in scope for arg in ("--scope", glob)]
    code, data, _ = cli(project, "principle", "prove", pid, "--grep", pattern, *globs, "--break", str(patch))
    assert code == 0 and data["proven"] is proven, data
    assert data["broken"]["result"] == ("fail" if proven else "pass"), data


def verified(cli, project: Path, tmp_path: Path, pattern, scope=PYTHON):
    pid, patch = ready(cli, project, tmp_path)  # the planted break prints 'x' in lib.py
    prove(cli, project, pid, patch, pattern, scope)
    lane = start(cli, project, "t1", "grep -qx new value.txt")
    data = finish(cli, lane, "t1", {"value.txt": "new\n", "tool.py": "def run():\n    print('new')\n"})
    assert results(data["evidence"])[f"principle {pid}"] == "pass"
    return lane, pid, patch


def refresh(cli, project, lane):
    tip = git(project, "rev-parse", "dev")
    code, step, _ = cli(lane, "next", "--session", "t1")
    assert code == 0 and step["ticket"] == "t1", step
    code, data = land(cli, lane, "t1")
    assert code == 1 and data["error"]["code"] == "unbound_verdict", data
    assert "factory verify t1" in data["error"]["message"]
    assert git(project, "rev-parse", "dev") == tip and settled(project)
    assert cli(lane, "run", "show", "t1")[1]["phase"] == "integrate"
    assert "factory verify t1 --session t1" in step["reason"] and "factory land" not in step["reason"], step
    code, data, _ = cli(lane, "verify", "t1", "--session", "t1", *TIMEOUT)
    assert code == 0, data
    return data


@pytest.mark.parametrize(("pattern", "scope"), [
    pytest.param(r"print\('x'", PYTHON, id="pattern"),
    pytest.param(PRINT, ("lib*.py", "*.pyi"), id="scope"),
])
def test_reproving_the_same_id_can_expose_a_violation(cli, project, tmp_path, pattern, scope):
    lane, pid, patch = verified(cli, project, tmp_path, pattern, scope)
    prove(cli, project, pid, patch, PRINT, PYTHON)
    data = refresh(cli, project, lane)
    assert (data["verdict"], data["phase"]) == ("fail", "build"), data
    failures = [(e["check"], e["detail"]) for e in data["evidence"] if e["result"] == "fail"]
    assert failures == [(f"principle {pid}", "violates at tool.py:2")]


def test_new_proof_reordered_globs_and_an_unrelated_note_keep_the_pass(cli, project, tmp_path):
    pattern = r"print\('x'"
    lane, pid, _ = verified(cli, project, tmp_path, pattern)
    patch = break_patch(project, tmp_path, "other.py", "print('x')\n")
    prove(cli, project, pid, patch, pattern, reversed(PYTHON))
    code, data, _ = cli(project, "intent", "append", "--type", "note", "--text", "Review docs later.")
    assert code == 0, data
    code, data = land(cli, lane, "t1")
    assert code == 0 and data["landed"] is True, data


def test_losing_proof_requires_a_fresh_pass_with_the_rule_advisory(cli, project, tmp_path):
    pattern = r"print\('x'"
    lane, pid, _ = verified(cli, project, tmp_path, pattern)
    patch = break_patch(project, tmp_path, "other.py", "VALUE = 1\n")
    prove(cli, project, pid, patch, pattern, PYTHON, proven=False)
    data = refresh(cli, project, lane)
    assert (data["verdict"], data["principles"]["advisory"]) == ("pass", [pid]), data
    assert f"principle {pid}" not in results(data["evidence"])
    code, data = land(cli, lane, "t1")
    assert code == 0 and data["landed"] is True, data


def test_successor_outside_the_lane_sees_changed_rules_before_switching(cli, project, tmp_path):
    lane, pid, patch = verified(cli, project, tmp_path, r"print\('x'")
    assert cli(lane, "run", "release", "t1", "--session", "t1")[0] == 0
    assert "factory land t1" in cli(project, "next", "--session", "other")[1]["reason"]
    prove(cli, project, pid, patch, PRINT, PYTHON)
    advice = cli(project, "next", "--session", "other")[1]["reason"]
    assert "factory begin t1" in advice and "factory verify t1" in advice and "factory land" not in advice


def test_new_rule_does_not_strand_a_completed_local_merge(cli, project, tmp_path):
    from test_authority import UNATTENDED

    lane, pid, patch = verified(cli, project, tmp_path, r"print\('x'")
    result = cli(lane, "land", "t1", "--session", "t1", env=UNATTENDED)[1]
    assert result["merge_ready"] and not result["landed"]
    git(project, "merge", "--no-ff", "-qm", "owner integration", "factory/t1")
    tip = git(project, "rev-parse", "HEAD")
    prove(cli, project, pid, patch, PRINT, PYTHON)
    assert "factory land t1" in cli(project, "next", "--session", "other")[1]["reason"]
    assert cli(lane, "run", "claim", "t1", "--session", "other")[0] == 0
    result = cli(lane, "land", "t1", "--session", "other")[1]
    assert result["landed"] and result["phase"] == "done"
    assert git(project, "rev-parse", "HEAD") == tip
