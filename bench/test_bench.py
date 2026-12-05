"""Local checks for the benchmark: graders behave as task.json says, and the helpers work.

Run: python3 -m pytest bench/test_bench.py -q -p no:cacheprovider   (no Docker, no claude)
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

BENCH = Path(__file__).resolve().parent
sys.path.insert(0, str(BENCH))

import run  # noqa: E402
import slop  # noqa: E402

TASKS = sorted(p.parent for p in (BENCH / "tasks").glob("*/task.json"))


def _pytest(cwd: Path, target: Path) -> int:
    env = {**os.environ, "PYTHONPATH": str(cwd), "PYTHONDONTWRITEBYTECODE": "1"}
    targets = target if isinstance(target, list) else [target]
    cmd = [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "--import-mode=importlib", *map(str, targets)]
    return subprocess.run(cmd, cwd=cwd, env=env, capture_output=True, text=True, check=False).returncode


def _variant(tmp_path: Path, task: Path, variant: str) -> Path:
    work = tmp_path / variant
    shutil.copytree(task / "repo", work)
    source = task / variant
    if variant == "solution" and (source / "step1").is_dir():
        source = source / f"step{len(run.step_prompts(task))}"  # a saga's final snapshot
    if variant != "untouched":
        shutil.copytree(source, work, dirs_exist_ok=True)
    shutil.copytree(task / "hidden", tmp_path / "grader")
    return work


SAGAS = [t for t in TASKS if (t / "hidden" / "step1").is_dir()]


def test_task_count():
    assert (len(TASKS), len(SAGAS)) == (18, 2)


@pytest.mark.parametrize("task", SAGAS, ids=lambda p: p.name)
def test_saga_steps_are_cumulative(task, tmp_path):
    """Each step's snapshot passes every hidden step so far and fails the next one."""
    steps = len(run.step_prompts(task))
    for k in range(1, steps + 1):
        work = tmp_path / f"s{k}"
        shutil.copytree(task / "repo", work)
        shutil.copytree(task / "solution" / f"step{k}", work, dirs_exist_ok=True)
        assert _pytest(work, [task / "hidden" / f"step{j}" for j in range(1, k + 1)]) == 0, k
        if k < steps:
            assert _pytest(work, task / "hidden" / f"step{k + 1}") != 0, k


@pytest.mark.parametrize("task", TASKS, ids=lambda p: p.name)
def test_visible_tests_pass_untouched(task, tmp_path):
    work = _variant(tmp_path, task, "untouched")
    assert _pytest(work, work / "tests") == 0


@pytest.mark.parametrize("task", TASKS, ids=lambda p: p.name)
def test_untouched_matches_task_json(task, tmp_path):
    want = json.loads((task / "task.json").read_text())["untouched"]
    work = _variant(tmp_path, task, "untouched")
    assert ("pass" if _pytest(work, tmp_path / "grader") == 0 else "fail") == want


@pytest.mark.parametrize("task", [t for t in TASKS if (t / "solution").is_dir()], ids=lambda p: p.name)
def test_solution_passes(task, tmp_path):
    work = _variant(tmp_path, task, "solution")
    assert _pytest(work, tmp_path / "grader") == 0
    assert _pytest(work, work / "tests") == 0


@pytest.mark.parametrize("task", [t for t in TASKS if (t / "wrong").is_dir()], ids=lambda p: p.name)
def test_wrong_change_fails(task, tmp_path):
    work = _variant(tmp_path, task, "wrong")
    assert _pytest(work, tmp_path / "grader") != 0


def test_slop_metrics_reward_the_refactor(tmp_path):
    task = BENCH / "tasks" / "refactor-slop"
    work = _variant(tmp_path, task, "solution")
    got = slop.metrics(task / "repo", work)
    assert (got["duplicate_bodies_before"], got["duplicate_bodies_after"], got["net_code_lines"] < 0) == (2, 0, True)


def test_slop_counts_unused_imports():
    assert slop.unused_imports("import os\nimport re\nre.compile('x')\n") == 1


def test_parse_result_reads_last_json_line():
    assert run.parse_result('noise\n{"total_cost_usd": 0.5}\n') == {"total_cost_usd": 0.5}


def test_claude_never_runs_in_dry_run():
    with pytest.raises(run.BenchError):
        run.claude_cli("unused", "--version", dry_run=True)


def test_containers_run_unattended_in_both_arms(monkeypatch):
    seen: list[list[str]] = []

    def fake_sh(args, timeout=300):
        seen.append(args)
        return subprocess.CompletedProcess(args, 0, "", "")

    monkeypatch.setattr(run, "sh", fake_sh)
    for with_auth in (True, False):
        run.start_container("img", "c", with_auth=with_auth)
    for args in seen:
        index = args.index("FACTORY_UNATTENDED=1")
        assert args[index - 1] == "--env" and index < args.index("img")


@pytest.mark.parametrize("env, expected", [
    ({"ANTHROPIC_API_KEY": "k", "CLAUDE_CODE_OAUTH_TOKEN": "t"}, ["CLAUDE_CODE_OAUTH_TOKEN"]),
    ({"CLAUDE_CODE_OAUTH_TOKEN": "t"}, ["CLAUDE_CODE_OAUTH_TOKEN"]),
    ({"ANTHROPIC_API_KEY": "k"}, ["ANTHROPIC_API_KEY"]),
    ({"ANTHROPIC_API_KEY": "", "CLAUDE_CODE_OAUTH_TOKEN": ""}, []),
])
def test_auth_vars_passes_one_variable(env: dict, expected: list):
    assert run.auth_vars(env) == expected


def test_denied_calls_names_tool_and_command():
    data = {"permission_denials": [
        {"tool_name": "Bash", "tool_input": {"command": "factory doctor; cat /opt/x"}},
        {"tool_name": "Read", "tool_input": {"file_path": "/etc/x"}},
    ]}
    assert run.denied_calls(data) == ["Bash: factory doctor; cat /opt/x", "Read: /etc/x"]


def test_main_stops_before_any_trial_without_auth(monkeypatch, tmp_path, capsys):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("CLAUDE_CODE_OAUTH_TOKEN", raising=False)
    monkeypatch.setattr(run, "check_marketplace", lambda: None)
    monkeypatch.setattr(run, "sh", lambda cmd, **kw: subprocess.CompletedProcess(cmd, 0, "", ""))
    monkeypatch.setattr(run, "RESULTS", tmp_path / "results")
    monkeypatch.setattr(run, "ROOT", tmp_path)
    assert run.main(["--tasks", "slugify-bug"]) == 2
    assert not (tmp_path / "results").exists()


def test_load_dotenv_auth_reads_only_auth_names(tmp_path):
    dotenv = tmp_path / ".env"
    dotenv.write_text("export CLAUDE_CODE_OAUTH_TOKEN='tok'\nOTHER=x\n# note\n")
    env: dict = {}
    assert run.load_dotenv_auth(dotenv, env) == ["CLAUDE_CODE_OAUTH_TOKEN"]
    assert env == {"CLAUDE_CODE_OAUTH_TOKEN": "tok"}


def test_load_dotenv_auth_keeps_shell_value(tmp_path):
    dotenv = tmp_path / ".env"
    dotenv.write_text("CLAUDE_CODE_OAUTH_TOKEN=file\n")
    env = {"CLAUDE_CODE_OAUTH_TOKEN": "shell"}
    run.load_dotenv_auth(dotenv, env)
    assert env["CLAUDE_CODE_OAUTH_TOKEN"] == "shell"
