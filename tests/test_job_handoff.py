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
