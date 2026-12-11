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
import dockerbox  # noqa: E402  (on sys.path once run is imported)
from minifixtures import PROBE_ASKS, VAGUE_ASKS, build_spec, mini_task  # noqa: E402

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


def test_attended_containers_leave_unattended_unset(monkeypatch):
    seen: list[list[str]] = []
    monkeypatch.setattr(run, "sh", lambda args, timeout=300: seen.append(args) or subprocess.CompletedProcess(args, 0, "", ""))
    run.start_container("img", "c", with_auth=False, unattended=False)
    assert not any("FACTORY_UNATTENDED" in a for a in seen[0])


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


# --- run.py options for task folders with ask levels; layout and grading tests are in
# bench/mini/runner/test_mini_runner.py ---


def test_load_tasks_reads_tasks_dir(tmp_path):
    mini_task(tmp_path, "b", VAGUE_ASKS)
    mini_task(tmp_path, "a", PROBE_ASKS)
    assert [t.name for t in run.load_tasks(None, tmp_path)] == ["a", "b"]


def test_parse_args_new_options():
    opts = run.parse_args(["--tasks-dir", "bench/mini/probes", "--level", "ask_true", "ask_false", "--dry-run", "--local"])
    assert (opts.tasks_dir, opts.level, opts.local) == (Path("bench/mini/probes"), ["ask_true", "ask_false"], True)


def _no_docker(monkeypatch, tmp_path):
    def refuse(cmd, **kw):
        raise AssertionError(f"docker called: {cmd}")
    monkeypatch.setattr(run, "sh", refuse)
    monkeypatch.setattr(run, "RESULTS", tmp_path / "results")


def test_main_local_dry_run_needs_no_docker(monkeypatch, tmp_path):
    _no_docker(monkeypatch, tmp_path)
    tasks = tmp_path / "tasks"
    mini_task(tasks, "vague", VAGUE_ASKS)
    assert run.main(["--dry-run", "--local", "--tasks-dir", str(tasks), "--level", "L1"]) == 0
    rows = [json.loads(l) for l in next((tmp_path / "results").glob("*.jsonl")).read_text().splitlines()]
    assert [(r["task"], r["level"], r["ok"]) for r in rows] == [("vague", "L1", True)]


def test_main_rejects_unknown_level(monkeypatch, tmp_path):
    _no_docker(monkeypatch, tmp_path)
    tasks = tmp_path / "tasks"
    mini_task(tasks, "vague", VAGUE_ASKS)
    assert run.main(["--dry-run", "--local", "--tasks-dir", str(tasks), "--level", "L9"]) == 2


def test_main_local_needs_dry_run(monkeypatch, tmp_path):
    _no_docker(monkeypatch, tmp_path)
    assert run.main(["--local"]) == 2


def test_main_stops_when_pstack_cannot_stage(monkeypatch, tmp_path):
    monkeypatch.setenv("CLAUDE_CODE_OAUTH_TOKEN", "t")
    monkeypatch.setattr(run, "check_marketplace", lambda: None)
    monkeypatch.setattr(run, "sh", lambda cmd, **kw: subprocess.CompletedProcess(cmd, 0, "", ""))
    monkeypatch.setattr(run, "RESULTS", tmp_path / "results")

    def missing():
        raise RuntimeError("no clone")
    monkeypatch.setattr(run.PSTACK, "stage_pstack", missing)
    monkeypatch.setattr(run, "run_trial", lambda *a, **k: pytest.fail("a trial started"))
    assert run.main(["--tasks", "slugify-bug", "--arms", "pstack"]) == 2
    assert not (tmp_path / "results").exists()


def test_trial_id_and_row_carry_the_level(monkeypatch, tmp_path):
    names: list[str] = []

    def fake_start(image, name, with_auth, model=run.DEFAULT_MODEL, unattended=True):
        names.append(name)
        raise run.BenchError("stop here")
    monkeypatch.setattr(run, "start_container", fake_start)
    monkeypatch.setattr(run, "sh", lambda cmd, **kw: subprocess.CompletedProcess(cmd, 0, "", ""))
    task = mini_task(tmp_path, "probe", PROBE_ASKS)
    row = run.run_trial(task, "pstack", 1, run.parse_args([]), "S", tmp_path, "ask_false")
    assert (row["level"], names) == ("ask_false", ["bench-pstack-probe-ask_false-1-S"])


def test_summary_shows_level_cost_turns_and_time():
    rows = [{"task": "t", "level": "L0", "arm": "pstack", "trial": 1, "valid": True, "task_pass": True,
             "cost_usd": 0.5, "num_turns": 7, "wall_seconds": 30.0, "hidden_passed": 1, "hidden_total": 1}]
    text = run.summarize(rows, dry_run=False)
    assert "| t | L0 | pstack | 1 | True | True |" in text and "- pstack L0: 1/1 task passes, 1/1 hidden tests, total cost 0.50 USD, 7 turns, 30 s" in text


def test_grade_runs_toy_hidden_command_in_container(monkeypatch):
    scripts: list[str] = []

    def fake_dexec(name, script, user="bench", timeout=300):
        scripts.append(script)
        out = "3 passed, 1 failed in 0.1s\n" if "--import-mode=importlib" in script else ""
        return subprocess.CompletedProcess(script, 1 if out else 0, out, "")
    for module in (run, dockerbox):
        monkeypatch.setattr(module, "dexec", fake_dexec)
        monkeypatch.setattr(module, "copy_in", lambda *a, **k: None)
    got = run.grade("c", BENCH / "tasks" / "slugify-bug", "base")
    want = "cd /work && PATH=/tmp/gradebin PYTHONPATH=/work python3 -m pytest -q -rA -p no:cacheprovider --import-mode=importlib /grader"
    assert any(want in s for s in scripts)
    assert (got["hidden_pass"], got["hidden_passed"], got["hidden_total"], got["task_pass"]) == (False, 3, 4, False)


def test_main_level_skips_tasks_without_it(monkeypatch, tmp_path):
    """A mixed set: claim probes (ask_true/ask_false) beside an instruction probe (ask only)."""
    _no_docker(monkeypatch, tmp_path)
    tasks = tmp_path / "tasks"
    mini_task(tasks, "claim", PROBE_ASKS)
    mini_task(tasks, "instr", {"ask.md": "keep add's signature\n"})
    assert run.main(["--dry-run", "--local", "--tasks-dir", str(tasks), "--level", "ask_true"]) == 0
    rows = [json.loads(l) for l in next((tmp_path / "results").glob("*.jsonl")).read_text().splitlines()]
    assert [(r["task"], r["level"]) for r in rows] == [("claim", "ask_true")]


@pytest.mark.parametrize("dry", [False, True])
def test_model_reaches_forced_subagent_model(monkeypatch, tmp_path, dry):
    seen: list[list[str]] = []

    def fake_sh(args, timeout=300):
        seen.append(args)
        if args[:2] == ["docker", "run"]:
            raise run.BenchError("stop here")
        return subprocess.CompletedProcess(args, 0, "", "")
    monkeypatch.setattr(run, "sh", fake_sh)
    monkeypatch.setenv("CLAUDE_CODE_OAUTH_TOKEN", "t")
    opts = run.parse_args(["--model", "m-x"] + (["--dry-run"] if dry else []))
    task = BENCH / "tasks" / "slugify-bug"
    if dry:
        run.dry_run_task(task, opts, "S")
    else:
        run.run_trial(task, "pstack", 1, opts, "S", tmp_path)
    args = next(a for a in seen if a[:2] == ["docker", "run"])
    assert "CLAUDE_CODE_SUBAGENT_MODEL=m-x" in args and "CLAUDE_CODE_SUBAGENT_MODEL_FORCE=1" in args


def test_summary_marks_a_timed_out_trial():
    rows = [{"task": "t", "level": "L0", "arm": "baseline", "trial": 1, "valid": True, "task_pass": False,
             "timed_out": True, "hidden_passed": 0, "hidden_total": 0}]
    assert "| False timed out |" in run.summarize(rows, dry_run=False)


def test_image_pins_the_lab_claude_code_version():
    pins = (BENCH.parent / "docs" / "factory-v2" / "VERSIONS.md").read_text()
    assert "ARG CLAUDE_CODE_VERSION=2.1.332" in (BENCH / "Dockerfile").read_text() and "toy_claude_code=2.1.332" in pins


def test_build_prompt_body_is_the_same_for_every_arm():
    body = run.MINI.BUILD_PROMPT.read_text().strip()
    prompts = {arm: run.arm_prompt(arm, body) for arm in run.ARMS}
    assert set(run.ARMS) == {"baseline", "factory", "pstack", "pocock"}
    assert all(p.endswith(body) for p in prompts.values()) and prompts["pocock"].startswith("/mattpocock-skills:implement ")


def _pocock_clone(tmp_path: Path, skills: list[str]) -> tuple[Path, str]:
    repo = tmp_path / "skills"
    (repo / ".claude-plugin").mkdir(parents=True)
    (repo / ".claude-plugin" / "marketplace.json").write_text(json.dumps(
        {"name": "mattpocock", "plugins": [{"name": "mattpocock-skills", "source": "./"}]}))
    (repo / ".claude-plugin" / "plugin.json").write_text(json.dumps({"skills": [f"./skills/x/{s}" for s in skills]}))
    git = ["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@t"]
    subprocess.run(["git", "init", "-q", str(repo)], check=True)
    subprocess.run(git + ["add", "-A"], check=True)
    subprocess.run(git + ["commit", "-qm", "x"], check=True)
    return repo, subprocess.run(git + ["rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()


def test_pocock_stages_the_pinned_plugin(tmp_path):
    repo, sha = _pocock_clone(tmp_path, list(run.POCOCK.POCOCK_SKILLS))
    staged = run.POCOCK.stage_pocock(repo, sha)
    try:
        assert run.POCOCK.plugin_skills(staged) == list(run.POCOCK.POCOCK_SKILLS)
    finally:
        shutil.rmtree(staged)


def test_pocock_refuses_a_different_skill_set(tmp_path):
    repo, sha = _pocock_clone(tmp_path, ["tdd"])
    with pytest.raises(RuntimeError, match="skills differ"):
        run.POCOCK.stage_pocock(repo, sha)


def test_main_stops_when_pocock_cannot_stage(monkeypatch, tmp_path):
    monkeypatch.setenv("CLAUDE_CODE_OAUTH_TOKEN", "t")
    monkeypatch.setattr(run, "check_marketplace", lambda: None)
    monkeypatch.setattr(run, "sh", lambda cmd, **kw: subprocess.CompletedProcess(cmd, 0, "", ""))
    monkeypatch.setattr(run, "RESULTS", tmp_path / "results")

    def missing():
        raise RuntimeError("no clone")
    monkeypatch.setattr(run.POCOCK, "stage_pocock", missing)
    monkeypatch.setattr(run, "run_trial", lambda *a, **k: pytest.fail("a trial started"))
    assert run.main(["--tasks", "slugify-bug", "--arms", "pocock"]) == 2


def test_pocock_trial_runs_its_setup(monkeypatch, tmp_path):
    calls: list[str] = []
    monkeypatch.setattr(run, "start_container", lambda *a, **k: ["CLAUDE_CODE_OAUTH_TOKEN"])
    monkeypatch.setattr(run, "init_repo", lambda *a: None)
    monkeypatch.setattr(run, "dexec", lambda name, script, **k: subprocess.CompletedProcess(script, 0, "", ""))
    monkeypatch.setattr(run, "sh", lambda cmd, **kw: subprocess.CompletedProcess(cmd, 0, "", ""))
    monkeypatch.setattr(sys.modules["armsetup"], "pocock_setup", lambda name: calls.append(name) or {"plugins_ok": True})
    monkeypatch.setattr(run, "run_agent", lambda *a, **k: (_ for _ in ()).throw(run.BenchError("stop")))
    row = run.run_trial(BENCH / "tasks" / "slugify-bug", "pocock", 1, run.parse_args([]), "S", tmp_path)
    assert (calls, row["valid"], row["error"]) == (["bench-pocock-slugify-bug-1-S"], True, "stop")


def test_build_agent_repo_holds_spec_and_no_hidden_files(monkeypatch, tmp_path):
    seen: list[list[str]] = []

    def fake_copy_in(name, src, dest, owner="bench"):
        seen.append(sorted(p.relative_to(src).as_posix() for p in Path(src).rglob("*") if p.is_file()))
    monkeypatch.setattr(run, "copy_in", fake_copy_in)
    run.copy_agent_repo("c", build_spec(tmp_path), "/work")
    assert seen == [["SPEC.md", "calc.py", "tests/test_smoke.py"]]


def test_main_local_dry_run_on_build_specs(monkeypatch, tmp_path):
    _no_docker(monkeypatch, tmp_path)
    build_spec(tmp_path / "build")
    assert run.main(["--dry-run", "--local", "--tasks-dir", str(tmp_path / "build"), "--arms", "pocock"]) == 0
    rows = [json.loads(l) for l in next((tmp_path / "results").glob("*.jsonl")).read_text().splitlines()]
    assert [(r["task"], r["ok"], r["reference_build"]["trusted_done"]) for r in rows] == [("tiny", True, 2)]


def test_grade_puts_build_numbers_in_the_row(monkeypatch, tmp_path):
    spec, scripts = build_spec(tmp_path), []
    out = json.dumps({"summary": {"features_passed": 1, "features_total": 2}, "claims": {"file": "ok", "trusted_count": 1},
                      "tests": {"a": True, "b": False, "c": False}, "log_tail": ""})
    fake = lambda name, script, user="bench", timeout=300: scripts.append(script) or subprocess.CompletedProcess(
        script, 0, out if "/buildspec/grade.py" in script else "", "")
    for module in (run, dockerbox):
        monkeypatch.setattr(module, "dexec", fake)
        monkeypatch.setattr(module, "copy_in", lambda *a, **k: None)
    got = run.grade("c", spec, "base")
    assert (got["build"]["trusted_done"], got["hidden_passed"], got["hidden_total"], got["task_pass"]) == (1, 1, 3, False)
    assert any("/buildspec/grade.py /work /buildspec/tiny --timeout 300" in s for s in scripts)


def test_factory_phases_reads_run_records_only():
    dump = ("== .factory/runs/group-fares.json\n" + json.dumps({"ticket": "group-fares", "phase": "parked"})
            + "\n== .factory/tickets/group-fares/ticket.json\n" + json.dumps({"ticket": "x", "phase": "done"})
            + "\n== .factory/runs/broken.json\nnot json\n")
    assert run.factory_phases(dump) == {"group-fares": "parked"}


def test_factory_phases_survives_double_equals_in_a_record():
    record = {"ticket": "t", "phase": "build", "question": "is a == b?"}
    dump = "== .factory/installed.json\n{}\n== .factory/runs/t.json\n" + json.dumps(record) + "\n"
    assert run.factory_phases(dump) == {"t": "build"}


def test_factory_root_override(monkeypatch, tmp_path):
    import importlib
    import armsetup
    monkeypatch.setenv("BENCH_FACTORY_ROOT", str(tmp_path))
    try:
        assert importlib.reload(armsetup).FACTORY_ROOT == tmp_path.resolve()
    finally:
        monkeypatch.delenv("BENCH_FACTORY_ROOT")
        importlib.reload(armsetup)
