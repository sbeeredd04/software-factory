"""factory begin, verify and seal, and the Stop hook."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

from conftest import PLUGIN, git, lock_examples

TICKET = "t1"
SESSION = "session-a"
ASK = "Fix the broken greeting so it returns hello."


def setup_committed(cli, project: Path) -> None:
    """Setup, then commit factory state so overrides are not an untracked protected diff."""
    code, data, _ = cli(project, "setup")
    assert code == 0, data
    git(project, "add", "-A")
    git(project, "commit", "-q", "-m", "factory setup")


def begin(cli, project: Path, *extra: str, ask: str = ASK):
    return cli(project, "begin", TICKET, "--session", SESSION, "--ask", ask, *extra)


def example(project: Path, body: str) -> Path:
    path = project / ".factory" / "tickets" / TICKET / "examples" / "accept-greeting.sh"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(body, encoding="utf-8")
    path.chmod(0o755)
    reject = path.parent / "NO_REJECT.md"
    if not reject.exists():
        reject.write_text("The greeting has no input to refuse.\n", encoding="utf-8")
    return path


DISCRIMINATING = """# run: sh .factory/tickets/t1/examples/accept-greeting.sh
grep -qx new value.txt
"""

ALWAYS_PASSES = """# run: sh .factory/tickets/t1/examples/accept-greeting.sh
exit 0
"""


def test_begin_refuses_an_unhealthy_project(cli, project):
    code, data, _ = begin(cli, project)
    assert code == 1 and data["error"]["code"] == "unhealthy"


def test_a_second_ticket_starts_from_a_branch_that_holds_no_ticket(cli, project):
    """Git keeps no empty folder: back on the first branch, tickets/ is gone until a ticket is committed there."""
    setup_committed(cli, project)
    assert begin(cli, project)[0] == 0
    git(project, "add", "-A")
    git(project, "commit", "-q", "-m", "first ticket")
    git(project, "switch", "-q", "main")
    assert not (project / ".factory" / "tickets").exists()
    code, data, _ = cli(project, "begin", "t2", "--session", "session-b", "--ask", ASK)
    assert (code, data.get("branch")) == (0, "factory/t2"), data


def test_begin_fast_lane_reaches_build_in_one_call(cli, project):
    setup_committed(cli, project)
    code, data, _ = begin(cli, project)
    assert code == 0, data
    assert data["lane"] == "fast"
    assert data["phase"] == "build"
    assert data["session"] == SESSION and data["ticket"] == TICKET
    assert data["lane_reason"] == "a specified fix"
    assert data["approval_required"] is False
    assert data["tier"] == "low"
    assert data["created_ticket"] is True and data["created_run"] is True
    assert git(project, "branch", "--show-current") == f"factory/{TICKET}"
    record = json.loads((project / ".factory" / "runs" / f"{TICKET}.json").read_text())
    assert [event["event"] for event in record["history"]] == [
        "created", "claimed", "advanced", "advanced",
    ]
    assert "tier" not in {event["event"] for event in record["history"]}


def test_begin_again_renews_the_claim_and_stays_in_build(cli, project):
    setup_committed(cli, project)
    assert begin(cli, project)[0] == 0
    code, data, _ = begin(cli, project)
    assert code == 0, data
    assert data["phase"] == "build" and data["created_run"] is False


def test_feature_ticket_takes_the_full_lane(cli, project):
    setup_committed(cli, project)
    folder = project / ".factory" / "tickets" / TICKET
    folder.mkdir(parents=True)
    (folder / "ticket.md").write_text("---\nkind: feature\n---\n\nAdd a report.\n", encoding="utf-8")
    code, data, _ = begin(cli, project, ask="Add a report.")
    assert code == 0, data
    assert (data["lane"], data["phase"], data["lane_reason"]) == ("full", "plan", "ticket kind is feature")


def test_new_subsystem_ask_takes_the_full_lane(cli, project):
    setup_committed(cli, project)
    code, data, _ = begin(cli, project, ask="Add a new subsystem for billing.")
    assert code == 0, data
    assert data["lane"] == "full" and data["phase"] == "plan"


def test_high_lane_stops_before_build(cli, project):
    setup_committed(cli, project)
    code, data, _ = begin(cli, project, "--lane", "high")
    assert code == 0, data
    assert data["lane"] == "high" and data["phase"] == "plan"
    assert data["tier"] == "high" and data["approval_required"] is True
    code, refused, _ = cli(
        project, "run", "advance", TICKET, "build", "--session", SESSION,
    )
    assert code == 1 and refused["error"]["code"] == "approval_required"


def test_lane_line_in_the_ask_is_honoured(cli, project):
    setup_committed(cli, project)
    code, data, _ = begin(cli, project, ask="lane: high\nFix the greeting.")
    assert code == 0, data
    assert data["lane"] == "high" and data["lane_reason"] == "named in the ask"


def test_verify_requires_base_fail_and_change_pass(cli, project):
    setup_committed(cli, project)
    assert begin(cli, project)[0] == 0
    example(project, DISCRIMINATING)
    code, data, _ = cli(project, "freeze", TICKET)
    assert code == 0, data
    (project / "value.txt").write_text("new\n", encoding="utf-8")
    code, data, _ = cli(project, "verify", TICKET, "--session", SESSION, "--timeout", "30")
    assert code == 0, data
    assert data["verdict"] == "pass" and data["phase"] == "integrate"
    assert data["reviewer"] == "skipped"
    names = {item["check"]: item["result"] for item in data["evidence"]}
    assert names[".factory/tickets/t1/examples/accept-greeting.sh"] == "pass"
    assert names["test"] == "skipped" and names["lint"] == "skipped"
    assert "bug-repro" not in names  # a begin-created ticket is a feature


def test_example_that_passes_on_the_base_fails_and_is_not_rewritten(cli, project):
    setup_committed(cli, project)
    assert begin(cli, project)[0] == 0
    path = example(project, ALWAYS_PASSES)
    before = path.read_bytes()
    lock_examples(project, TICKET)
    code, data, _ = cli(project, "verify", TICKET, "--session", SESSION, "--timeout", "30")
    assert code == 0, data
    assert data["verdict"] == "fail" and data["phase"] == "build"
    assert data["tier"] == "low"  # only paths and size set the tier (AD-10)
    item = next(item for item in data["evidence"] if item["check"].endswith("accept-greeting.sh"))
    assert item["result"] == "fail" and "does not discriminate" in item["detail"]
    assert path.read_bytes() == before


def test_lock_mismatch_stops_as_mismatch(cli, project):
    setup_committed(cli, project)
    assert begin(cli, project)[0] == 0
    path = example(project, DISCRIMINATING)
    assert cli(project, "freeze", TICKET)[0] == 0
    path.write_text(path.read_text(encoding="utf-8") + "\n", encoding="utf-8")
    code, data, _ = cli(project, "verify", TICKET, "--session", SESSION, "--timeout", "30")
    assert code == 0, data
    assert data["verdict"] == "mismatch" and data["phase"] == "parked"
    assert any(item["check"] == "verify-lock" and item["result"] == "fail" for item in data["evidence"])


def bug_ticket(project: Path) -> None:
    folder = project / ".factory" / "tickets" / TICKET
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "ticket.md").write_text(f"---\nkind: bug\n---\n\n{ASK}\n", encoding="utf-8")


def ticket_text(project: Path) -> str:
    return (project / ".factory" / "tickets" / TICKET / "ticket.md").read_text(encoding="utf-8")


def test_new_ask_is_a_feature_ticket_that_keeps_its_lane(cli, project):
    setup_committed(cli, project)
    assert begin(cli, project)[0] == 0
    text = ticket_text(project)
    assert text.startswith("---\nkind: feature\n---\n") and text.rstrip().endswith("lane: fast")
    code, data, _ = begin(cli, project, ask="Fix the greeting again.")
    assert code == 0, data
    assert (data["lane"], data["phase"], data["lane_reason"]) == ("fast", "build", "named in the ticket")


def test_stored_ask_keeps_only_the_chosen_lane(cli, project):
    setup_committed(cli, project)
    code, data, _ = begin(cli, project, "--lane", "fast", ask="Add a report.\nlane: full")
    assert code == 0, data
    text = ticket_text(project)
    assert text.count("lane:") == 1 and "lane: fast" in text


def test_fast_ask_without_a_discriminating_check_fails(cli, project):
    setup_committed(cli, project)
    assert begin(cli, project)[0] == 0
    code, data, _ = cli(project, "verify", TICKET, "--session", SESSION, "--timeout", "30")
    assert code == 0, data
    names = {item["check"]: item["result"] for item in data["evidence"]}
    assert (data["verdict"], names.get("discriminate"), "bug-repro" in names) == ("fail", "fail", False)


def test_failed_verify_keeps_the_tier_and_spends_the_budget(cli, project):
    setup_committed(cli, project)
    assert begin(cli, project)[0] == 0
    results = [
        cli(project, "verify", TICKET, "--session", SESSION, "--timeout", "30")[1] for _ in range(4)
    ]
    assert [r["verdict"] for r in results] == ["fail"] * 4
    record = json.loads((project / ".factory" / "runs" / f"{TICKET}.json").read_text())
    assert (results[-1]["phase"], record["tier"], "escalated" in results[-1]) == ("parked", "low", False)
    assert "budget of 3 attempts is spent" in record["question"]


def test_change_test_runs_the_new_test_file_with_the_configured_runner(cli, project):
    runner = f"{sys.executable} -m pytest -q -p no:cacheprovider"
    assert cli(project, "setup")[0] == 0
    assert cli(project, "config", "set-checks", "--test", runner)[0] == 0
    assert cli(project, "setup")[0] == 0
    (project / "app.py").write_text("VALUE = 1\n", encoding="utf-8")
    git(project, "add", "-A")
    git(project, "commit", "-q", "-m", "app")
    assert begin(cli, project)[0] == 0
    tests = project / "tests"
    tests.mkdir()
    (tests / "test_value.py").write_text(
        "import pathlib, sys\n"
        "sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))\n"
        "import app\n\n\n"
        "def test_value():\n"
        "    assert app.VALUE == 2\n",
        encoding="utf-8",
    )
    (tests / "data.json").write_text("{}\n", encoding="utf-8")
    (project / "app.py").write_text("VALUE = 2\n", encoding="utf-8")
    code, data, _ = cli(project, "verify", TICKET, "--session", SESSION, "--timeout", "120")
    assert code == 0, data
    changed = [(item["command"], item["result"]) for item in data["evidence"] if item["check"] == "change-test"]
    assert changed == [(f"{runner} tests/test_value.py", "pass")]
    assert data["verdict"] == "pass"


def test_bug_without_a_discriminating_check_fails(cli, project):
    setup_committed(cli, project)
    bug_ticket(project)
    assert begin(cli, project)[0] == 0
    code, data, _ = cli(project, "verify", TICKET, "--session", SESSION, "--timeout", "30")
    assert code == 0, data
    assert data["verdict"] == "fail"
    assert any(item["check"] == "bug-repro" and "no reproduction commit" in item["detail"] for item in data["evidence"])


def test_reproduction_commit_fails_before_the_fix_and_passes_after(cli, project):
    code, data, _ = cli(project, "setup")
    assert code == 0, data
    code, data, _ = cli(project, "config", "set-checks", "--test", "python3 tests/test_app.py")
    assert code == 0, data
    code, data, _ = cli(project, "setup")
    assert code == 0, data
    (project / "app.py").write_text("VALUE = 1\n", encoding="utf-8")
    bug_ticket(project)
    git(project, "add", "-A")
    git(project, "commit", "-q", "-m", "app")
    assert begin(cli, project)[0] == 0
    tests = project / "tests"
    tests.mkdir()
    (tests / "test_app.py").write_text(
        "import pathlib, sys\n"
        "sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))\n"
        "import app\n"
        "raise SystemExit(0 if app.VALUE == 2 else 1)\n",
        encoding="utf-8",
    )
    git(project, "add", "tests/test_app.py")
    git(project, "commit", "-q", "-m", f"test(app): reproduce {TICKET}")
    (project / "app.py").write_text("VALUE = 2\n", encoding="utf-8")
    code, data, _ = cli(project, "verify", TICKET, "--session", SESSION, "--timeout", "30")
    assert code == 0, data
    assert data["verdict"] == "pass" and data["phase"] == "integrate"
    assert any(item["check"] == "bug-repro" and item["result"] == "pass" for item in data["evidence"])


def test_protected_diff_parks_at_high_instead_of_passing(cli, project):
    setup_committed(cli, project)
    assert begin(cli, project)[0] == 0
    workflow = project / ".github" / "workflows" / "ci.yml"
    workflow.parent.mkdir(parents=True)
    workflow.write_text("name: ci\n", encoding="utf-8")
    code, data, _ = cli(project, "verify", TICKET, "--session", SESSION, "--timeout", "30")
    assert code == 0, data
    assert (data["phase"], data["tier"], data["verdict"]) == ("parked", "high", None)
    record = json.loads((project / ".factory" / "runs" / f"{TICKET}.json").read_text())
    assert "protected path" in record["question"]


def test_a_high_tier_by_size_alone_is_reported_and_never_parks_verify(cli, project):
    setup_committed(cli, project)
    assert begin(cli, project)[0] == 0
    example(project, DISCRIMINATING)
    assert cli(project, "freeze", TICKET)[0] == 0
    (project / "notes.txt").write_text("line\n" * 700, encoding="utf-8")
    (project / "value.txt").write_text("new\n", encoding="utf-8")
    code, data, _ = cli(project, "verify", TICKET, "--session", SESSION, "--timeout", "30")
    assert code == 0, data
    assert (data["tier"], data["reviewer"], data["verdict"], data["phase"]) == ("high", "advisory", "pass", "integrate")
    assert "escalated" not in data


def test_check_timeout_is_environment(cli, project):
    code, data, _ = cli(project, "setup")
    assert code == 0, data
    code, data, _ = cli(
        project, "config", "set-checks", "--test", "python3 -c 'import time; time.sleep(30)'",
    )
    assert code == 0, data
    code, data, _ = cli(project, "setup")
    assert code == 0, data
    git(project, "add", "-A")
    git(project, "commit", "-q", "-m", "checks")
    code, data, _ = begin(cli, project, "--lane", "full", ask="Add a new subsystem for reports.")
    assert code == 0 and data["phase"] == "plan", data
    code, data, _ = cli(project, "run", "advance", TICKET, "build", "--session", SESSION)
    assert code == 0, data
    code, data, _ = cli(project, "verify", TICKET, "--session", SESSION, "--timeout", "1", "--whole-suite")
    assert code == 0, data
    assert data["verdict"] == "environment" and data["phase"] == "parked"
    assert any("timeout" in item["detail"] for item in data["evidence"])


def test_seal_without_a_remote_finishes_and_does_not_push(cli, project):
    setup_committed(cli, project)
    assert begin(cli, project)[0] == 0
    example(project, DISCRIMINATING)
    assert cli(project, "freeze", TICKET)[0] == 0
    (project / "value.txt").write_text("new\n", encoding="utf-8")
    git(project, "add", "value.txt")
    git(project, "commit", "-q", "-m", "feat: the value")  # seal reports what the branch's commits hold
    code, data, _ = cli(project, "verify", TICKET, "--session", SESSION, "--timeout", "30")
    assert code == 0 and data["verdict"] == "pass", data
    code, data, _ = cli(project, "seal", TICKET, "--session", SESSION)
    assert code == 0, data
    assert data["phase"] == "done" and data["remote"] is False
    assert data["pushed"] is False and data["integrated"] is False and data["next"] is None
    record = json.loads((project / ".factory" / "runs" / f"{TICKET}.json").read_text())
    assert record["phase"] == "done" and record["claim"] is None
    assert any(event["event"] == "report" for event in record["history"])
    verify_line, feature_line = data["report"]["trailers"]
    assert verify_line.startswith("Factory-Verify: pass ") and feature_line == "Factory-Feature: none"
    assert verify_line.split()[-1] not in ("unknown", "e3b0c44298fc")  # not the digest of an empty patch


def test_seal_with_a_remote_does_not_push(cli, project, tmp_path: Path):
    setup_committed(cli, project)
    assert begin(cli, project)[0] == 0
    example(project, DISCRIMINATING)
    assert cli(project, "freeze", TICKET)[0] == 0
    (project / "value.txt").write_text("new\n", encoding="utf-8")
    git(project, "add", "value.txt")
    git(project, "commit", "-q", "-m", "feat: the value")  # seal reports what the branch's commits hold
    assert cli(project, "verify", TICKET, "--session", SESSION, "--timeout", "30")[0] == 0
    bare = tmp_path / "origin.git"
    git(project, "init", "--bare", "-q", str(bare))
    git(project, "remote", "add", "origin", str(bare))
    code, data, _ = cli(project, "seal", TICKET, "--session", SESSION)
    assert code == 0, data
    assert data["remote"] is True and data["pushed"] is False and data["phase"] == "integrate"
    listed = subprocess.run(
        ["git", "--git-dir", str(bare), "rev-parse", "--verify", f"refs/heads/factory/{TICKET}"],
        capture_output=True, text=True,
    )
    assert listed.returncode != 0


def test_seal_before_verify_is_refused(cli, project):
    setup_committed(cli, project)
    assert begin(cli, project)[0] == 0
    code, data, _ = cli(project, "seal", TICKET, "--session", SESSION)
    assert code == 1 and data["error"]["code"] == "wrong_phase"


def test_stop_blocks_while_background_tasks_are_running(cli, project):
    code, data, raw = cli(
        project, "stop", stdin=json.dumps({"background_tasks": [{"id": "bash-1"}]}),
    )
    assert code == 0, raw
    assert data["decision"] == "block"
    assert "wait" in data["reason"].lower()


def test_stop_allows_an_empty_background_list(cli, project):
    code, data, raw = cli(project, "stop", stdin=json.dumps({"background_tasks": []}))
    assert code == 0 and data is None and raw.strip() == ""


def test_stop_allows_a_missing_list(cli, project):
    code, data, _ = cli(project, "stop", stdin="{}")
    assert code == 0 and data is None


def test_stop_records_that_it_fired(cli, project, tmp_path: Path, monkeypatch):
    log = tmp_path / "stop.jsonl"
    monkeypatch.setenv("FACTORY_STOP_LOG", str(log))
    code, data, _ = cli(project, "stop", stdin=json.dumps({"background_tasks": [{"id": "1"}]}))
    assert code == 0 and data["decision"] == "block"
    row = json.loads(log.read_text(encoding="utf-8").strip())
    assert row == {"fired": True, "blocked": True}


def test_stop_hook_script_matches_the_cli(tmp_path: Path):
    script = PLUGIN / "factory_cli" / "stop_hook.py"
    log = tmp_path / "stop.jsonl"
    env = {**os.environ, "FACTORY_STOP_LOG": str(log)}
    proc = subprocess.run(
        [sys.executable, str(script)],
        input=json.dumps({"backgroundTasks": []}),
        capture_output=True, text=True, env=env, check=False,
    )
    assert proc.returncode == 0 and proc.stdout.strip() == ""
    assert json.loads(log.read_text(encoding="utf-8"))["blocked"] is False


RUNNER = f"{sys.executable} -m pytest -q -p no:cacheprovider"
VALUE_TEST = "import app\n\n\ndef test_value():\n    assert app.VALUE == 2\n"
RED_TEST = "def test_legacy():\n    assert False, 'red before the change'\n"


def checked_project(cli, project: Path, command: str, files: dict[str, str]) -> None:
    """Configure one test command, add app.py and files, commit, and begin a fast ask."""
    (project / ".gitignore").write_text("__pycache__/\n", encoding="utf-8")
    (project / "app.py").write_text("VALUE = 1\nOTHER = 1\n", encoding="utf-8")
    for rel, text in files.items():
        (project / rel).parent.mkdir(parents=True, exist_ok=True)
        (project / rel).write_text(text, encoding="utf-8")
    for args in (("setup",), ("config", "set-checks", "--test", command), ("setup",)):
        assert cli(project, *args)[0] == 0
    git(project, "add", "-A")
    git(project, "commit", "-q", "-m", "app")
    assert begin(cli, project)[0] == 0


def verify_change(
    cli, project: Path, app: str, timeout: str = "120", add_test: bool = True, whole: bool = False,
) -> dict:
    if add_test:
        (project / "tests").mkdir(exist_ok=True)
        (project / "tests" / "test_value.py").write_text(VALUE_TEST, encoding="utf-8")
    (project / "app.py").write_text(app, encoding="utf-8")
    git(project, "add", "-A")
    git(project, "commit", "-q", "-m", "value two")
    extra = ("--whole-suite",) if whole else ()
    code, data, _ = cli(project, "verify", TICKET, "--session", SESSION, "--timeout", timeout, *extra)
    assert code == 0, data
    return data


def results(data: dict, check: str) -> list[str]:
    return [item["result"] for item in data["evidence"] if item["check"] == check]


def test_verify_keeps_recipe_proof_with_its_command(cli, tmp_path):
    from dynrepos import PYTHON_PYTEST, make_repo

    project = make_repo(tmp_path / "checks", {**PYTHON_PYTEST, "app.py": "VALUE = 1\n"})
    command = "python3 -m pytest -q"
    added = command + " -x"
    code, proof, _ = cli(project, "profile", "prove", "--test", command)
    assert code == 0 and proof["recipe"]["commands"][0]["break"]["seen_failing"], proof
    assert cli(project, "setup")[0] == 0
    assert cli(project, "config", "set-checks", "--test", command, "--test", added, "--lint", command)[0] == 0
    assert cli(project, "setup", "--commit")[0] == 0
    assert begin(cli, project)[0] == 0

    missing = verify_change(cli, project, "VALUE = 2\n", add_test=False)
    assert missing["verdict"] == "fail" and results(missing, "discriminate") == ["fail"]
    fixed = verify_change(cli, project, "VALUE = 2\n")
    assert fixed["verdict"] == "pass" and fixed["unproven_checks"] == [added, command], fixed
    assert "Advisory" in fixed["brief"] and f"test {added}" in fixed["brief"]
    assert f"lint {command}" in fixed["brief"]


def test_configured_suite_red_on_the_base_is_inconclusive(cli, project):
    checked_project(cli, project, RUNNER, {"tests/test_legacy.py": RED_TEST})
    data = verify_change(cli, project, "VALUE = 2\nOTHER = 1\n", whole=True)
    assert (results(data, "test"), data["verdict"]) == (["inconclusive"], "pass")
    assert data["inconclusive"] == [f"test: {RUNNER}"]


def test_a_runner_that_cannot_be_aimed_falls_back_to_the_configured_command(cli, project, tmp_path: Path):
    log = tmp_path / "runs.log"
    suite = f"echo run >> {log}\nexit 1\n"
    checked_project(cli, project, "sh run.sh", {"run.sh": suite})
    data = verify_change(cli, project, "VALUE = 2\nOTHER = 1\n", add_test=False)
    detail = [item["detail"] for item in data["evidence"] if item["check"] == "test"][0]
    assert results(data, "test") == ["inconclusive"] and detail.startswith("scope fell back to the configured command")
    assert log.read_text().count("run") == 2  # the change, then the base


def test_configured_suite_the_change_breaks_is_a_fail(cli, project):
    other = "import app\n\n\ndef test_other():\n    assert app.OTHER == 1\n"
    checked_project(cli, project, RUNNER, {"tests/test_other.py": other})
    data = verify_change(cli, project, "VALUE = 2\nOTHER = 2\n")
    detail = [item["detail"] for item in data["evidence"] if item["check"] == "test"][0]
    assert (results(data, "test"), data["verdict"]) == (["fail"], "fail")
    assert detail.startswith("passes on the base")


def test_base_run_that_does_not_finish_keeps_the_failure(cli, project):
    slow = "import sys, time\nimport app\n\nif app.VALUE == 1:\n    time.sleep(30)\nsys.exit(1)\n"
    checked_project(cli, project, "python3 check.py", {"check.py": slow})
    data = verify_change(cli, project, "VALUE = 2\nOTHER = 1\n", timeout="3", add_test=False, whole=True)
    detail = [item["detail"] for item in data["evidence"] if item["check"] == "test"][0]
    assert (results(data, "test"), "did not finish" in detail) == (["fail"], True)


def test_configured_command_that_names_the_changed_test_is_not_a_whole_suite(cli, project):
    checked_project(cli, project, "python3 tests/test_value.py", {})
    data = verify_change(cli, project, "VALUE = 3\nOTHER = 1\n")
    assert (results(data, "change-test"), data["verdict"]) == (["fail"], "fail")


def test_the_fair_base_keeps_ignored_files_so_a_regression_is_a_fail(cli, project):
    """The base side runs in the project, so git-ignored files (deps, builds, venvs) are there.

    A separate base checkout had none, read red, and hid this regression as inconclusive
    (docs/ARCHITECTURE.md AD-9).
    """
    other = "import app\nimport deps.helper\n\n\ndef test_other():\n    assert app.OTHER == deps.helper.EXPECTED\n"
    checked_project(cli, project, RUNNER, {"tests/test_other.py": other})
    (project / ".gitignore").write_text("__pycache__/\ndeps/\n", encoding="utf-8")
    (project / "deps").mkdir()
    (project / "deps" / "helper.py").write_text("EXPECTED = 1\n", encoding="utf-8")
    git(project, "add", "-A")
    git(project, "commit", "-q", "-m", "ignore deps")
    data = verify_change(cli, project, "VALUE = 2\nOTHER = 2\n")
    assert (results(data, "change-test"), results(data, "test")) == (["pass"], ["fail"])
    assert data["verdict"] == "fail"


def test_whole_suite_runs_once_on_the_change(cli, project, tmp_path: Path):
    log = tmp_path / "runs.log"
    suite = (
        f"echo run >> {log}\n"
        "for t in tests/test_*.py; do python3 -m pytest -q -p no:cacheprovider $t || exit 1; done\n"
    )
    checked_project(cli, project, "sh run.sh", {"run.sh": suite, "tests/test_legacy.py": RED_TEST})
    data = verify_change(cli, project, "VALUE = 2\nOTHER = 1\n")  # cannot be aimed: the default runs it
    assert (results(data, "change-test"), results(data, "test")) == (["inconclusive"], ["inconclusive"])
    assert all(
        item["detail"].startswith("scope fell back") for item in data["evidence"] if item["check"] in ("test", "change-test")
    )
    assert (results(data, "discriminate"), data["verdict"]) == (["fail"], "fail")
    assert log.read_text().count("run") == 3  # base and change for change-test, base for test


def test_verify_prints_the_brief_first(cli, project):
    setup_committed(cli, project)
    assert begin(cli, project)[0] == 0
    example(project, DISCRIMINATING)
    assert cli(project, "freeze", TICKET)[0] == 0
    (project / "value.txt").write_text("new\n", encoding="utf-8")
    _code, _data, raw = cli(project, "verify", TICKET, "--session", SESSION, "--timeout", "30")
    assert raw.splitlines()[1].startswith('  "brief": "verdict pass, phase integrate'), raw
