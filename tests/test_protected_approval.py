"""Protected changes need a current decision even when a run enters verify by hand."""

import pytest

from test_first_run import set_up
from test_plan_approval import move
from test_runs import S, T, record_file, verdict
from test_runs_gates import ok


@pytest.fixture
def workflow(cli, project):
    set_up(cli, project)
    begun = ok(cli(project, "begin", T, "--session", S, "--ask", "Fix the missing workflow", "--lane", "fast"))
    assert begun["phase"] == "build"
    path = project / ".github/workflows/ci.yml"
    path.parent.mkdir(parents=True)
    path.write_text("name: ci\n", encoding="utf-8")
    (project / "test_workflow.py").write_text(
        "from pathlib import Path\n\ndef test_workflow():\n    assert Path('.github/workflows/ci.yml').is_file()\n",
        encoding="utf-8",
    )
    return path


def verify(cli, project):
    return ok(cli(project, "verify", T, "--session", S))


def test_verify_checks_protected_changes_after_manual_advance(cli, project, workflow):
    ok(move(cli, project, "verify"))
    result = verify(cli, project)
    assert (result["phase"], result["verdict"]) == ("parked", "mismatch")
    assert [item["check"] for item in result["evidence"]] == ["approval"]


def test_manual_pass_cannot_skip_protected_approval(cli, project, workflow, tmp_path):
    ok(move(cli, project, "verify"))
    before = record_file(project).read_bytes()
    code, data, _ = verdict(cli, project, tmp_path, "pass")
    assert code == 1 and data["error"]["code"] == "approval_required", data
    assert record_file(project).read_bytes() == before


@pytest.mark.parametrize("edit", ["README.md", ".github/workflows/ci.yml"])
def test_verify_accepts_only_the_approved_protected_content(cli, project, workflow, edit):
    request = verify(cli, project)["plan_request"]
    ok(move(cli, project, "ground", "--approve-plan", request["id"]))
    ok(move(cli, project, "plan"))
    ok(move(cli, project, "build", "--detail", request["plan"]))
    (project / edit).write_text("name: cd\n", encoding="utf-8")
    result = verify(cli, project)
    if project / edit == workflow:
        assert (result["phase"], result["verdict"], result["evidence"]) == ("parked", None, [])
        assert result["plan_request"]["id"] != request["id"]
    else:
        assert (result["phase"], result["verdict"]) == ("integrate", "pass"), result
