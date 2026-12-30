"""Verify the downstream consumer even when its input comes through an untested feature."""

from conftest import git
from test_features import _verify_project, add
from test_land import finish, integration, land, results, settled, start


def test_verify_catches_a_regression_beyond_an_untested_intermediate(cli, project):
    (project / "receipt.sh").write_text('printf "receipt %s\\n" "$(cat value.txt)"\n')
    _verify_project(cli, project, example=True)  # Only value.txt changes, from old to new.
    add(cli, project, "fare", "--status", "shipped", "--file", "value.txt",
        "--writes", "total", "--test", "test -s value.txt")
    add(cli, project, "receipts", "--status", "shipped", "--file", "receipt.sh",
        "--reads", "total", "--writes", "receipt-lines")
    add(cli, project, "export", "--status", "shipped", "--reads", "receipt-lines",
        "--test", "sh receipt.sh | grep -qx 'receipt old'")
    add(cli, project, "seats", "--status", "shipped", "--reads", "capacity", "--test", "false")

    code, data, _ = cli(project, "verify", "t2", "--session", "s", "--timeout", "30")
    assert code == 0, data
    checks = {e["check"]: e for e in data["evidence"] if e["check"].startswith("feature ")}
    assert data["verdict"] == "fail", checks
    assert {k: e["result"] for k, e in checks.items()} == {
        "feature fare": "pass", "feature receipts": "skipped", "feature export": "fail",
    }
    assert [e["check"] for e in data["evidence"] if e["result"] in ("fail", "error")] == ["feature export"]
    assert checks["feature export"]["detail"].startswith("passes on the base, fails on the change")
    assert (project / "value.txt").read_text() == "new\n"


def test_land_rechecks_a_downstream_consumer_against_the_new_integration_tip(cli, project):
    (project / "receipt.sh").write_text("cat a.txt\n")
    (project / "limit.txt").write_text("2\n")
    integration(cli, project)  # a.txt starts at 1.
    add(cli, project, "fare", "--status", "shipped", "--file", "a.txt", "--writes", "total")
    add(cli, project, "receipts", "--status", "shipped", "--file", "receipt.sh",
        "--reads", "total", "--writes", "receipt-lines")
    add(cli, project, "export", "--status", "shipped", "--file", "limit.txt",
        "--reads", "receipt-lines", "--test", 'test "$(sh receipt.sh)" -le "$(cat limit.txt)"')
    lane = start(cli, project, "raise", "grep -qx 2 a.txt")
    verified = finish(cli, lane, "raise", {"a.txt": "2\n"})

    # Each checkout meets its own limit. Only the merged tree exceeds it.
    (project / "limit.txt").write_text("1\n")
    git(project, "add", "limit.txt")
    git(project, "commit", "-qm", "Lower export limit")
    tip = git(project, "rev-parse", "HEAD")
    code, data = land(cli, lane, "raise")
    assert code == 0, data
    assert (data["landed"], data["phase"]) == (False, "build")
    assert results(verified["evidence"])["feature export"] == "pass"
    assert results(data["evidence"])["feature export"] == "fail"
    assert git(project, "rev-parse", "HEAD") == tip and settled(project)
