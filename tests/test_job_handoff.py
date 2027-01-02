"""Late job receipts remain separate when an expired claim changes owners."""
import json

from factory_cli import runs
from test_run_job import report
from test_runs import LATER, T, record_file, start


def test_successor_resolves_one_job_while_another_remains_open(cli, project):
    start(cli, project)
    for key in ("catalog", "archive"):
        assert report(cli, project, key)[0] == 0

    claim = ("run", "claim", T, "--session", "replacement")
    code, denial, _ = cli(project, *claim)
    assert code == 1 and denial["error"]["code"] == "claimed_by_other"
    code, acquired, _ = cli(project, *claim, env=LATER)
    assert code == 0 and acquired["taken_over"] is True

    path = record_file(project)
    takeover = json.loads(path.read_bytes())
    assert runs.job_summary(takeover)["active"] == ["archive", "catalog"]
    code, stale = report(cli, project, "catalog", "finished", 0, env=LATER)
    assert code == 1 and stale["error"]["code"] == "claimed_by_other"
    assert json.loads(path.read_bytes()) == takeover

    successor = {"session": "replacement", "env": LATER}
    assert report(cli, project, "catalog", "failed", 1, **successor)[1]["recorded"]
    first = json.loads(path.read_bytes())
    assert runs.job_summary(first) == {
        "active": ["archive"],
        "latest": {"job": "catalog", "state": "failed", "exit_code": 1},
    }
    assert not report(cli, project, "catalog", "failed", 1, **successor)[1]["recorded"]
    assert json.loads(path.read_bytes()) == first

    assert report(cli, project, "archive", "finished", 0, **successor)[1]["recorded"]
    final = json.loads(path.read_bytes())
    assert runs.job_summary(final)["active"] == []
    assert final["phase"] == takeover["phase"]
    assert final["claim"] == takeover["claim"]
    jobs = cli(project, "assignment", T, env=LATER)[1]["run"]["jobs"]
    assert jobs["earlier_failures"] == [{"job": "catalog", "state": "failed", "exit_code": 1}]
    assert jobs["latest"]["job"] == "archive" and not jobs["active"]


def test_success_does_not_hide_another_jobs_failure_at_handoff(cli, project):
    start(cli, project)
    for key in ("export", "catalog", "manifest"):
        assert report(cli, project, key)[0] == 0
    assert report(cli, project, "export", "failed", 17)[0] == 0
    assert report(cli, project, "catalog", "finished", 0)[0] == 0

    before = record_file(project).read_bytes()
    status = cli(project, "status", "--work", "--ticket", T, env=LATER)[1]["runs"][0]
    assignment = cli(project, "assignment", T, env=LATER)[1]["run"]
    failed = {"job": "export", "state": "failed", "exit_code": 17}
    passed = {"job": "catalog", "state": "finished", "exit_code": 0}
    assert status["jobs"] == {"started_without_exit": ["manifest"], "latest_exit": passed,
                              "earlier_failures": [failed]}
    assert assignment["jobs"] == {"active": ["manifest"], "latest": passed, "earlier_failures": [failed]}
    assert status["claim"] == assignment["claim"] == "expired"
    assert status["last_verdict"] is None
    assert record_file(project).read_bytes() == before


def test_job_note_limits_earlier_failures_and_keeps_latest_exit_separate():
    history = [{"event": "job", "detail": {"job": f"batch-{n}", "state": "failed", "exit_code": n}}
               for n in range(1, 6)]
    note = runs.job_note({"history": history})
    assert "batch-1" not in note and "1 more" in note
    for n in range(2, 6):
        assert note.count(f"batch-{n}") == 1
    assert "Last reported job batch-5 failed (exit 5)" in note
