"""Verify the downstream consumer even when its input comes through an untested feature."""

import subprocess

from conftest import git
from factory_cli import binding, feature_select, shell, verify_shell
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
        "--test", 'test "$(sh receipt.sh)" = "receipt old"')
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


def test_feature_pipelines_use_the_recorded_check_rule_on_both_trees(cli, project):
    _verify_project(cli, project, example=True)
    for name, probe in (("regression", "grep -qx old value.txt"), ("existing", "false"), ("ok", "test -s value.txt")):
        add(cli, project, name, "--status", "verified", "--file", "value.txt", "--test", probe + " | cat")

    code, data, _ = cli(project, "verify", "t2", "--session", "s")
    assert code == 0, data
    checks = {e["check"]: e["result"] for e in data["evidence"] if e["check"].startswith("feature ")}
    supports_pipefail = subprocess.run(["/bin/sh", "-c", "set -o pipefail"], capture_output=True).returncode == 0
    if supports_pipefail:
        assert checks == {"feature ok": "pass", "feature regression": "fail", "feature existing": "inconclusive"}
        assert data["verdict"] == "fail"
    else:
        assert checks == {"feature " + name: "error" for name in ("ok", "existing", "regression")}
        assert data["verdict"] == "environment"


def test_unavailable_pipefail_never_records_success(tmp_path, monkeypatch):
    from types import SimpleNamespace

    probes = []

    def unsupported(command, cwd, timeout):
        probes.append(command)
        return {"result": "fail"}

    monkeypatch.setattr(verify_shell, "run_once", unsupported)
    selected = {"skipped": [], "tests": [{"feature": name, "command": "(false)|cat"} for name in ("a", "b")]}
    items = feature_select.verify_evidence(SimpleNamespace(project=tmp_path), None, 10, selected)
    assert probes == ["set -o pipefail"]
    assert [i["result"] for i in items] == ["error", "error"]
    assert all("without a pipe" in i["detail"] for i in items)


def test_only_pipelines_lose_their_old_feature_pass():
    import hashlib
    import json

    piped = ("false | cat", "false|cat", 'status="$(false | cat)"', r"grep old value\ #1.txt | cat")
    plain = ("true || false", "echo 'a|b'", "echo '|'", "echo ok >| output", "echo ok # | cat")
    for command in piped + plain:
        tests = [{"feature": "a", "command": command}]
        old = hashlib.sha256(json.dumps([{}, tests], sort_keys=True).encode("ascii")).hexdigest()
        now = binding.snapshot([], {}, {"tests": tests})
        assert (now["digest"] != old) == (command in piped)
        assert shell.may_pipe(command) == (command in piped)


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


def test_land_preserves_a_verified_feature_check_missing_on_dev(cli, project):
    (project / "limit.txt").write_text("10\n")
    integration(cli, project)
    capacity = 'test -s batch.txt && test "$(cat batch.txt)" -le "$(cat limit.txt)"'
    legacy = "test -s legacy-batch.txt"
    add(cli, project, "export", "--status", "verified", "--file", "batch.txt",
        "--test", capacity, "--test", legacy)
    lane = start(cli, project, "export", 'test "$(cat batch.txt)" -gt 0')

    def checks(data):
        return {e["command"]: e["result"] for e in data["evidence"] if e["check"] == "feature export"}

    verified = finish(cli, lane, "export", {"batch.txt": "8\n"})
    assert checks(verified) == {capacity: "pass", legacy: "inconclusive"}

    # Both failures exit 1. The tip has no batch yet. The merged batch exceeds its new limit.
    (project / "limit.txt").write_text("5\n")
    git(project, "commit", "-qam", "Lower the export limit")
    tip = git(project, "rev-parse", "dev")
    assert subprocess.run(["/bin/sh", "-c", capacity], cwd=project).returncode == 1
    code, rejected = land(cli, lane, "export")
    assert code == 0, rejected
    assert results(rejected["evidence"])["regress export/examples/accept-it.sh"] == "pass"
    assert checks(rejected) == {capacity: "fail", legacy: "inconclusive"}, rejected
    assert (rejected["landed"], rejected["phase"]) == (False, "build")
    assert git(project, "rev-parse", "dev") == tip and settled(project)
    assert not (project / ".factory/cache/land.json").exists()

    finish(cli, lane, "export", {"batch.txt": "5\n"})
    code, repaired = land(cli, lane, "export")
    assert code == 0 and repaired["landed"] and repaired["phase"] == "done", repaired
    assert checks(repaired) == {capacity: "pass", legacy: "inconclusive"}
    assert (project / "batch.txt").read_text() == "5\n" and settled(project)
