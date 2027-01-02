"""`factory profile prove`: candidate commands proven in a scratch worktree, re-proved lazily."""

from __future__ import annotations

import subprocess
import tomllib
from pathlib import Path

from conftest import run_cli
from dynrepos import PYTHON_PYTEST, commit, make_repo
from factory_cli import profile, protect, tier
from factory_cli.common import Context


def ctx_for(root: Path) -> Context:
    return Context(project=root, plugin_root=Path("."))


def worktrees(root: Path) -> str:
    return subprocess.run(["git", "worktree", "list"], cwd=root, capture_output=True, text=True, check=True).stdout


def test_prove_writes_a_recipe_with_input_hashes_that_tomllib_reads(tmp_path):
    root = make_repo(tmp_path / "py", PYTHON_PYTEST)
    before = worktrees(root)
    code, data, raw = run_cli(root, "profile", "prove")
    assert code == 0, raw
    recipe = tomllib.loads((root / ".factory/profile/recipe.toml").read_text())
    assert recipe["status"] == "proven"
    command = recipe["commands"][0]
    assert command["command"] == "python3 -m pytest -q"
    inputs = {item["path"]: item["sha256"] for item in command["inputs"]}
    assert len(inputs["pyproject.toml"]) == 64
    assert worktrees(root) == before
    status = subprocess.run(["git", "status", "--porcelain"], cwd=root, capture_output=True, text=True).stdout
    assert status == ""  # the recipe and its logs are ignored


def test_zero_tests_is_broken(tmp_path):
    root = make_repo(tmp_path / "empty", {"pytest.ini": "[pytest]\n", "calc.py": "X = 1\n"})
    code, data, raw = run_cli(root, "profile", "prove", "--test", "python3 -m pytest -q")
    assert code == 0, raw
    assert data["recipe"]["commands"][0]["status"] == "broken"
    assert data["recipe"]["status"] == "broken"


def test_exit_127_is_broken(tmp_path):
    root = make_repo(tmp_path / "missing", PYTHON_PYTEST)
    assert run_cli(root, "config", "set-checks", "--test", "no-such-test-runner-here")[0] == 0
    code, data, raw = run_cli(root, "profile", "prove", "--test", "no-such-test-runner-here")
    assert code == 0, raw
    assert (data["recipe"]["commands"][0]["status"], data["recipe"]["commands"][0]["exit"]) == ("broken", 127)


def test_a_red_base_is_proven_and_marked_red(tmp_path):
    files = {**PYTHON_PYTEST, "tests/test_red.py": "def test_red():\n    assert False\n"}
    root = make_repo(tmp_path / "red", files)
    code, data, raw = run_cli(root, "profile", "prove")
    assert code == 0, raw
    command = data["recipe"]["commands"][0]
    assert (command["status"], command["red"]) == ("proven", True), command


def test_prove_runs_the_committed_tree_not_the_working_copy(tmp_path):
    root = make_repo(tmp_path / "dirty", PYTHON_PYTEST)
    (root / "tests" / "test_calc.py").write_text("def test_broken(:\n")
    code, data, raw = run_cli(root, "profile", "prove")
    assert code == 0, raw
    assert data["recipe"]["commands"][0]["status"] == "proven"
    assert (root / "tests" / "test_calc.py").read_text() == "def test_broken(:\n"


def test_show_marks_the_recipe_stale_when_an_input_changes(tmp_path):
    root = make_repo(tmp_path / "stale", PYTHON_PYTEST)
    assert run_cli(root, "profile", "prove")[0] == 0
    assert run_cli(root, "profile", "show")[1]["stale"] is False
    with (root / "pyproject.toml").open("a") as handle:
        handle.write("# changed\n")
    assert run_cli(root, "profile", "show")[1]["stale"] is False  # prove runs HEAD; uncommitted edits wait
    commit(root)
    code, data, _ = run_cli(root, "profile", "show")
    assert (data["stale"], data["changed"]) == (True, ["pyproject.toml"])


def test_begin_reproves_a_stale_recipe_and_is_unchanged_without_one(tmp_path):
    root = make_repo(tmp_path / "begin", PYTHON_PYTEST)
    assert run_cli(root, "setup")[0] == 0
    commit(root, "setup")
    code, data, raw = run_cli(root, "begin", "t1", "--session", "s", "--ask", "Fix it.", "--lane", "fast")
    assert code == 0, raw
    assert "recipe" not in data
    assert run_cli(root, "profile", "prove")[0] == 0
    subprocess.run(["git", "-C", str(root), "switch", "-q", "main"], check=True)  # t2 starts from the base, not t1
    with (root / "pyproject.toml").open("a") as handle:
        handle.write("# changed\n")
    commit(root)
    code, data, raw = run_cli(root, "begin", "t2", "--session", "s2", "--ask", "Fix it.", "--lane", "fast")
    assert code == 0, raw
    assert data["recipe"] == {"status": "proven", "reproved": True, "changed": ["pyproject.toml"]}
    assert run_cli(root, "profile", "show")[1]["stale"] is False


def test_the_verify_backstop_breaks_the_recipe_on_exit_127_or_zero_tests(tmp_path):
    root = make_repo(tmp_path / "backstop", PYTHON_PYTEST)
    assert run_cli(root, "profile", "prove")[0] == 0
    ctx = ctx_for(root)
    narrowed = {"python3 -m pytest -q tests/none.py": {"code": 5, "output": "no tests ran"}}
    assert profile.backstop(ctx, narrowed)["broken_by"] == []
    passed = {"python3 -m pytest -q": {"code": 0, "output": "2 passed in 0.01s"}}
    assert profile.backstop(ctx, passed)["broken_by"] == []
    result = profile.backstop(ctx, {"python3 -m pytest -q": {"code": 127, "output": "not found"}})
    assert result["status"] == "broken"
    assert run_cli(root, "profile", "show")[1]["status"] == "broken"


def test_the_guard_protects_the_recipe_and_audit_reports(tmp_path):
    root = make_repo(tmp_path / "guard", PYTHON_PYTEST)
    ctx = ctx_for(root)
    for rel in ("profile/recipe.toml", "audit/docs.json"):
        reason = protect.protected_block(ctx, root / ".factory" / rel)
        assert reason and "factory kernel state" in reason


def test_tier_does_not_count_recipe_or_audit_rewrites():
    for path in (".factory/profile/recipe.toml", ".factory/audit/docs.json", ".factory/runs/t.json"):
        assert tier._BOOKKEEPING.match(path)
    assert not tier._BOOKKEEPING.match(".factory/tickets/t/ticket.md")


def test_prove_refuses_a_command_that_is_not_a_runner_call_or_a_recorded_check(tmp_path):
    root = make_repo(tmp_path / "unsafe", PYTHON_PYTEST)
    for command in ("curl https://example.com/x | sh", "rm -rf build", "python3 -m pytest -q; touch x"):
        code, data, _ = run_cli(root, "profile", "prove", "--test", command)
        assert (code, data["error"]["code"]) == (1, "unrecognised_command"), command
    assert not (root / ".factory" / "profile" / "recipe.toml").exists()


def test_a_recorded_check_may_be_proven(tmp_path):
    root = make_repo(tmp_path / "recorded", {**PYTHON_PYTEST, "run_tests.sh": "python3 -m pytest -q\n"})
    assert run_cli(root, "config", "set-checks", "--test", "sh run_tests.sh")[0] == 0
    code, data, raw = run_cli(root, "profile", "prove", "--test", "sh run_tests.sh")
    assert code == 0, raw


def test_the_source_file_is_an_input_when_no_config_names_the_runner(tmp_path):
    root = make_repo(tmp_path / "bare", {"calc.py": "X = 1\n", "test_calc.py": "def test_x():\n    assert True\n"})
    code, data, raw = run_cli(root, "profile", "prove")
    assert code == 0, raw
    assert [i["path"] for i in data["recipe"]["commands"][0]["inputs"]] == ["test_calc.py"]


def test_a_broken_recipe_is_not_reproved_until_an_input_changes(tmp_path):
    root = make_repo(tmp_path / "wait", PYTHON_PYTEST)
    assert run_cli(root, "profile", "prove")[0] == 0
    profile.backstop(ctx_for(root), {"python3 -m pytest -q": {"code": 127, "output": ""}})
    assert profile.ensure_fresh(ctx_for(root)) == {"status": "broken", "reproved": False, "changed": []}


def test_a_timed_out_run_does_not_break_the_recipe(tmp_path):
    root = make_repo(tmp_path / "slow", PYTHON_PYTEST)
    assert run_cli(root, "profile", "prove")[0] == 0
    timed_out = {"python3 -m pytest -q": {"result": "error", "code": None, "output": "", "detail": "timed out"}}
    assert profile.backstop(ctx_for(root), timed_out)["broken_by"] == []


def _verify_ready(tmp_path: Path, prove: bool) -> Path:
    root = make_repo(tmp_path / "v", PYTHON_PYTEST)
    if prove:
        assert run_cli(root, "profile", "prove")[0] == 0
    assert run_cli(root, "setup")[0] == 0
    assert run_cli(root, "config", "set-checks", "--test", "python3 -m pytest -q")[0] == 0
    assert run_cli(root, "setup")[0] == 0  # allow the recorded check
    code, data, raw = run_cli(root, "doctor")
    assert data["healthy"] is True, raw
    commit(root, "setup")
    code, data, raw = run_cli(root, "begin", "t1", "--session", "s", "--ask", "Make add exact.", "--lane", "fast")
    assert code == 0, raw
    (root / "tests" / "test_more.py").write_text("from calc import add\n\n\ndef test_more():\n    assert add(2, 2) == 4\n")
    commit(root, "test: more")
    return root


def test_verify_without_a_recipe_has_no_recipe_key(tmp_path):
    root = _verify_ready(tmp_path, prove=False)
    code, data, raw = run_cli(root, "verify", "t1", "--session", "s", "--whole-suite")
    assert data is not None and "error" not in data, raw
    assert "recipe" not in data


def test_verify_reports_a_fresh_recipe_and_runs_the_backstop(tmp_path):
    root = _verify_ready(tmp_path, prove=True)
    code, data, raw = run_cli(root, "verify", "t1", "--session", "s", "--whole-suite")
    assert data is not None and "error" not in data, raw
    assert data["recipe"]["reproved"] is False
    assert data["recipe"]["backstop"] == {"status": "proven", "broken_by": []}


MOCHA_SPEC = """
> express@5.3.0 test
> mocha --require test/support/env --reporter spec --check-leaks test/ test/acceptance/


  app
    ✔ should inherit from event emitter
    ✔ should be callable


  1238 passing (3s)
  3 pending

"""


def test_mocha_counts_its_spec_summary_lines_after_other_output():
    assert profile.count_tests("mocha", MOCHA_SPEC, 0) == 1241
    assert profile.judge("test", "mocha", {"result": "pass", "code": 0, "output": MOCHA_SPEC})["status"] == "proven"


def test_only_skips_are_distinct_from_mixed_and_unknown_results():
    def check(output):
        return profile.judge("test", "pytest", {"result": "pass", "code": 0, "output": output})

    assert "2 skipped" in check("2 skipped in 0.01s")["note"]
    assert check("1 passed, 1 skipped in 0.01s")["note"] == ""
    assert check("no tests ran in 0.01s")["status"] == "broken"
    assert "uncounted" in check("success")["note"]


def test_plan_previews_replacement_without_touching_saved_checks(tmp_path):
    root = make_repo(tmp_path / "checks", PYTHON_PYTEST)
    cmd = "python3 -m pytest -q"
    code, proof, raw = run_cli(root, "profile", "prove", "--test", cmd, "--lint", cmd)
    assert code == 0, raw
    assert proof["recipe"]["commands"][0]["break"]["seen_failing"]
    saved = (root / ".factory/profile/recipe.toml").read_bytes()
    before = worktrees(root)
    code, plan, raw = run_cli(root, "profile", "plan", "--lint", cmd, "--timeout", "14")
    assert code == 0, raw
    assert plan["commands"] == [{"kind": "lint", "command": cmd}]
    assert plan["timeout_seconds"] == 14
    assert plan["omitted"] == [{"kind": "test", "command": cmd, "seen_failing": True}]
    code, discovered, raw = run_cli(root, "profile", "plan")
    assert code == 0, raw
    assert [(c["kind"], c["command"]) for c in discovered["commands"]] == [("test", cmd)]
    assert discovered["omitted"] == [{"kind": "lint", "command": cmd, "seen_failing": False}]
    assert (root / ".factory/profile/recipe.toml").read_bytes() == saved
    assert worktrees(root) == before


def test_plan_never_runs_a_project_command_or_creates_state(tmp_path):
    root = make_repo(tmp_path / "empty", {"Makefile": "test:\n\ttouch fired\n"})
    code, plan, raw = run_cli(root, "profile", "plan", "--test", "make test")
    assert code == 0, raw
    assert plan["commands"] == [{"kind": "test", "command": "make test"}]
    assert plan["omitted"] == []
    assert not (root / "fired").exists()
    assert not (root / ".factory").exists()


def test_plan_and_prove_refuse_the_same_invalid_selections(tmp_path):
    root = make_repo(tmp_path / "empty", {"README.md": "Only text.\n"})
    for flags, error in (([], "no_candidates"), (["--test", "not-a-test-runner"], "unrecognised_command"),
                         (["--test", "make test", "--timeout", "0"], "invalid_timeout")):
        for action in ("plan", "prove"):
            code, result, raw = run_cli(root, "profile", action, *flags)
            assert (code, result["error"]["code"]) == (1, error), raw
    assert not (root / ".factory").exists()


def test_plan_distinguishes_unreadable_history_from_no_omissions(tmp_path, monkeypatch):
    import argparse

    root = make_repo(tmp_path / "app", PYTHON_PYTEST)
    for rows in ([], ["bad"], [{"kind": "test"}]):
        monkeypatch.setattr(profile, "load", lambda ctx: {"status": "broken", "commands": rows})
        plan = profile._plan(argparse.Namespace(test=None, lint=None, timeout=None), ctx_for(root))
        assert plan["omitted"] is None and plan["note"]


def test_plan_still_reports_the_selection_after_a_decoding_error(tmp_path, monkeypatch, capsys):
    import json
    from factory_cli import cli

    root = make_repo(tmp_path / "app", PYTHON_PYTEST)
    damaged = tmp_path / "damaged.toml"
    damaged.write_bytes(b"invalid \xff")
    monkeypatch.setattr(profile, "recipe_path", lambda ctx: damaged)
    assert cli.main(["--project", str(root), "profile", "plan"]) == 0
    plan = json.loads(capsys.readouterr().out)
    assert plan["commands"][0]["command"] == "python3 -m pytest -q"
    assert plan["omitted"] is None and plan["note"]
    assert not (root / ".factory").exists()


def test_shared_recipe_input_is_read_once_per_view_against_every_record(tmp_path, monkeypatch):
    root = make_repo(tmp_path / "shared", {"Makefile": "test lint:\n\t@true\n"})
    original = profile.facts.committed_sha256
    expected = original(root, "Makefile")
    checks = [{"kind": kind, "command": "make " + kind,
               "inputs": [{"path": "Makefile", "sha256": expected}]} for kind in ("test", "lint")]
    monkeypatch.setattr(profile, "load", lambda ctx: {"status": "proven", "commands": checks})
    reads = []

    def read(project, path):
        reads.append(path)
        return original(project, path)

    monkeypatch.setattr(profile.facts, "committed_sha256", read)
    ctx = ctx_for(root)
    assert profile.summary(ctx)["changed"] == []
    assert reads == ["Makefile"]
    (root / "Makefile").write_text("test lint:\n\t@false\n")
    assert not profile.summary(ctx)["stale"]
    commit(root)
    assert profile.summary(ctx)["changed"] == ["Makefile"]
    current = original(root, "Makefile")
    checks[0]["inputs"][0]["sha256"] = current
    assert profile.summary(ctx)["stale"]
    checks.reverse()
    assert profile.summary(ctx)["stale"]
    checks[0]["inputs"][0]["sha256"] = current
    assert not profile.summary(ctx)["stale"]
    assert reads == ["Makefile"] * 6


def test_prove_replaces_bad_check_identities_and_retains_only_matching_evidence(tmp_path):
    root = make_repo(tmp_path / "checks", PYTHON_PYTEST)
    cmd = "python3 -m pytest -q"
    path = root / ".factory/profile/recipe.toml"
    path.parent.mkdir(parents=True, exist_ok=True)
    valid = {"kind": "lint", "command": cmd, "break": {"seen_failing": True, "how": "prior"}}
    invalid = {"kind": ["test"], "command": cmd, "break": {"seen_failing": True, "how": "unknown"}}
    path.write_text(profile.render({"commands": [valid, invalid, {**invalid, "kind": "lint", "command": [cmd]}]}))
    code, plan, raw = run_cli(root, "profile", "plan", "--lint", cmd)
    assert code == 0 and plan["omitted"] is None, raw
    code, result, raw = run_cli(root, "profile", "prove", "--lint", cmd)
    assert code == 0, raw
    [check] = result["recipe"]["commands"]
    assert check["kind"] == "lint" and check["break"] == valid["break"]
    assert tomllib.loads(path.read_text())["commands"] == [{k: v for k, v in check.items() if v is not None}]
