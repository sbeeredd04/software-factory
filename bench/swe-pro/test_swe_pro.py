"""Tests for the SWE-bench Pro harness helpers that run on the host (no Harbor needed)."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))

import run_swe_pro  # noqa: E402
import summarize  # noqa: E402

TASK_TOML = """[verifier]
network_mode = "public"

[agent]
network_mode = "no-network"
timeout_sec = 3000.0

[environment]
network_mode = "public"
docker_image = "ghcr.io/example:task-1"
"""


def test_wilson_interval_brackets_the_rate():
    lo, hi = summarize.wilson(5, 10)
    assert lo < 0.5 < hi


def test_wilson_handles_zero_trials():
    assert summarize.wilson(0, 0) == (0.0, 0.0)


def test_mcnemar_no_discordant_pairs_is_one():
    assert summarize.mcnemar_exact(0, 0) == 1.0


def test_mcnemar_lopsided_pairs_are_significant():
    assert summarize.mcnemar_exact(0, 10) < 0.01


def test_read_ids_accepts_commas_and_files(tmp_path):
    ids = tmp_path / "ids.txt"
    ids.write_text("# pilot\na,b\nc\n")
    assert run_swe_pro.read_ids(str(ids)) == ["a", "b", "c"]


def test_open_network_copy_opens_only_the_agent_phase(tmp_path, monkeypatch):
    vendor = tmp_path / "v2"
    (vendor / "tasks" / "task-1").mkdir(parents=True)
    (vendor / "tasks" / "task-1" / "task.toml").write_text(TASK_TOML)
    monkeypatch.setattr(run_swe_pro, "VENDOR", vendor)
    copy = run_swe_pro.open_network_copy("task-1", tmp_path / "out")
    text = (copy / "task.toml").read_text()
    assert text.count('network_mode = "public"') == 3


def test_open_network_copy_rejects_a_task_without_a_locked_agent(tmp_path, monkeypatch):
    vendor = tmp_path / "v2"
    (vendor / "tasks" / "task-1").mkdir(parents=True)
    (vendor / "tasks" / "task-1" / "task.toml").write_text(TASK_TOML.replace("no-network", "public"))
    monkeypatch.setattr(run_swe_pro, "VENDOR", vendor)
    with pytest.raises(SystemExit):
        run_swe_pro.open_network_copy("task-1", tmp_path / "out")


def _trial(job: Path, name: str, reward: float, arm_meta: dict | None = None,
           exception: dict | None = None) -> None:
    trial = job / name
    (trial / "agent").mkdir(parents=True)
    (trial / "regrade").mkdir()
    (trial / "verifier").mkdir()
    (trial / "config.json").write_text("{}")
    (trial / "result.json").write_text(json.dumps({"exception_info": exception}))
    (trial / "regrade" / "regrade.json").write_text(json.dumps({"reward": reward}))
    (trial / "verifier" / "reward.txt").write_text(f"{reward}\n")
    init = {"type": "system", "subtype": "init", "plugins": [{"name": "factory"}]}
    result = {"type": "result", "total_cost_usd": 0.5, "num_turns": 3, "duration_ms": 1000, "usage": {}}
    (trial / "agent" / "claude-code.txt").write_text(json.dumps(init) + "\n" + json.dumps(result) + "\n")
    (trial / "agent" / "bench-meta.json").write_text(json.dumps(arm_meta or {}))


def test_summary_pairs_trials_by_task_and_attempt(tmp_path):
    run = tmp_path / "run"
    _trial(run / "baseline__t1", "t1__a", 0.0)
    _trial(run / "factory__t1", "t1__b", 1.0, {"plugins_ok": True})
    rows = summarize.collect(run)
    assert summarize.paired(rows) == [(False, True)]


def test_factory_trial_without_plugins_is_invalid(tmp_path):
    run = tmp_path / "run"
    _trial(run / "factory__t1", "t1__b", 1.0, {"plugins_ok": False})
    assert not summarize.valid(summarize.collect(run)[0])


def test_audit_flags_a_github_fetch():
    events = [{"type": "assistant", "message": {"content": [
        {"type": "tool_use", "name": "Bash", "input": {"command": "curl https://github.com/x/y"}}]}}]
    calls = summarize.tool_inputs(events)
    assert summarize.AUDIT["github"].search(calls[0])


def test_loaded_but_unused_factory_does_not_count_as_loop_ran(tmp_path):
    run = tmp_path / "run"
    _trial(run / "factory__t1", "t1__b", 1.0, {"plugins_ok": True, "factory_runs": {"runs": []}})
    row = summarize.collect(run)[0]
    assert (summarize.valid(row), row["loop_ran"]) == (True, False)


def test_a_factory_doctor_call_counts_as_loop_ran():
    call = json.dumps({"type": "tool_use", "name": "Bash", "input": {"command": "factory doctor"}})
    assert summarize.loop_ran([call], {"runs": []})


def test_audit_ignores_a_go_import_path():
    call = json.dumps({"type": "tool_use", "name": "Edit", "input": {"new_string": '"github.com/x/y/model"'}})
    assert not summarize.AUDIT["github"].search(call)


def test_session_totals_sum_turns_across_resumptions():
    results = [{"num_turns": 66, "duration_ms": 146000, "total_cost_usd": 0.68},
               {"num_turns": 4, "duration_ms": 15000, "total_cost_usd": 0.68}]
    assert summarize.session_totals(results)["num_turns"] == 70


def test_session_totals_keep_the_cumulative_cost():
    results = [{"total_cost_usd": 0.5}, {"total_cost_usd": 0.68}]
    assert summarize.session_totals(results)["total_cost_usd"] == 0.68


def test_a_run_record_counts_as_loop_ran():
    assert summarize.loop_ran([], {"runs": [{"ticket": "t-1"}]})


TIMEOUT = {"exception_type": "AgentTimeoutError", "policy": {"has_valid_reward": True}}
SETUP_FAILED = {"exception_type": "NetworkConnectionError", "policy": {"has_valid_reward": False}}


def test_an_agent_timeout_is_a_scored_outcome(tmp_path):
    run = tmp_path / "run"
    _trial(run / "baseline__t1", "t1__a", 0.0, exception=TIMEOUT)
    assert summarize.valid(summarize.collect(run)[0])


def test_a_setup_failure_voids_the_trial(tmp_path):
    run = tmp_path / "run"
    _trial(run / "baseline__t1", "t1__a", 0.0, exception=SETUP_FAILED)
    assert not summarize.valid(summarize.collect(run)[0])


def test_pairing_skips_invalid_trials(tmp_path):
    run = tmp_path / "run"
    _trial(run / "baseline__t1", "t1__a", 0.0, exception=SETUP_FAILED)
    _trial(run / "baseline__t1", "t1__b", 1.0)
    _trial(run / "factory__t1", "t1__c", 0.0, {"plugins_ok": True})
    assert summarize.paired(summarize.collect(run)) == [(True, False)]


def _capture_in(tmp_path: Path, factory: bool) -> list[str]:
    """Run the real CAPTURE script against a local repo laid out like a task container."""
    import capture as arms
    app, state, logs = tmp_path / "app", tmp_path / "state", tmp_path / "logs"
    for d in (app, state, logs):
        d.mkdir()
    script = (arms.CAPTURE.replace(arms.STATE, str(state)).replace("/logs/agent", str(logs))
              .replace("git -C /app", f"git -C {app}").replace("echo /app", f"echo {app}"))
    setup = "git add -A; git commit -qm 'factory setup';" if factory else ""
    prepare = f"""set -e; cd {app}; git init -q; git config user.email t@t; git config user.name t
echo base > a.txt; git add -A; git commit -qm base
mkdir dump; echo r1 > dump/x.aof; echo r1 > 'dump/sp ace.rdb'
git ls-files --others --exclude-standard > {state}/untracked_at_start
{setup} git rev-parse HEAD > {state}/setup_sha
echo fix >> a.txt; echo r2 > dump/x.aof; echo new > b.txt; git add -A; git commit -qm agent
echo more >> a.txt; echo r3 > 'dump/sp ace.rdb'
"""
    subprocess.run(["sh", "-c", prepare], check=True, capture_output=True)
    subprocess.run(["sh", "-c", script], check=True, capture_output=True)
    patch = (logs / "model.patch").read_text()
    return [line.split()[2] for line in patch.splitlines() if line.startswith("diff --git")]


@pytest.mark.parametrize("factory", [False, True])
def test_capture_keeps_agent_work_and_drops_preexisting_untracked_files(tmp_path, factory):
    assert _capture_in(tmp_path, factory) == ["a/a.txt", "a/b.txt"]


def test_tool_inputs_skip_events_whose_message_is_text():
    events = [{"type": "assistant", "message": "rate limited"}]
    assert summarize.tool_inputs(events) == []


def test_pairing_matches_trials_from_the_same_pass(tmp_path):
    rows = []
    for run, (a, f) in {"r1": (1.0, 0.0), "r2": (0.0, 1.0)}.items():
        _trial(tmp_path / run / "baseline__t1", f"t1__{run}a", a)
        _trial(tmp_path / run / "factory__t1", f"t1__{run}b", f, {"plugins_ok": True})
        rows += summarize.collect(tmp_path / run)
    assert sorted(summarize.paired(rows)) == [(False, True), (True, False)]


def _job(root: Path, reward, exception_type: str | None = None) -> Path:
    job = root / "baseline__t1"
    trial = job / "t1__a"
    (trial / "regrade").mkdir(parents=True)
    info = {"exception_type": exception_type} if exception_type else None
    (trial / "result.json").write_text(json.dumps({"exception_info": info}))
    (trial / "regrade" / "regrade.json").write_text(json.dumps({"reward": reward}))
    return job


def test_a_graded_job_is_skipped_on_resume(tmp_path):
    assert run_swe_pro.job_outcome(_job(tmp_path, 0.0), 1)[0] == "scored"


def test_an_ungraded_job_is_void(tmp_path):
    assert run_swe_pro.job_outcome(_job(tmp_path, None, "NetworkConnectionError"), 1)[0] == "void"


def test_an_auth_failure_is_fatal(tmp_path):
    _, kinds = run_swe_pro.job_outcome(_job(tmp_path, None, "AgentAuthenticationError"), 1)
    assert kinds & run_swe_pro.FATAL


def test_set_aside_moves_a_void_job_out_of_the_run(tmp_path):
    job = _job(tmp_path / "jobs" / "r1", None)
    run_swe_pro.set_aside(job, "r1")
    assert (not job.exists(), (tmp_path / "jobs" / "r1-void" / "baseline__t1.0").is_dir()) == (True, True)


def test_sign_test_compares_per_task_rates_and_drops_ties(tmp_path):
    rows = []
    outcomes = {"t1": ([1.0, 1.0], [1.0, 0.0]), "t2": ([0.0], [1.0]), "t3": ([1.0], [1.0])}
    for task, (base, fac) in outcomes.items():
        for i, reward in enumerate(base):
            _trial(tmp_path / "r" / f"baseline__{task}", f"{task}__a{i}", reward)
        for i, reward in enumerate(fac):
            _trial(tmp_path / "r" / f"factory__{task}", f"{task}__b{i}", reward, {"plugins_ok": True})
    assert summarize.task_signs(summarize.collect(tmp_path / "r")) == (1, 1)


def test_rows_record_the_harness_commit(tmp_path):
    _trial(tmp_path / "r" / "baseline__t1", "t1__a", 1.0, {"harness_commit": "abc"})
    assert summarize.collect(tmp_path / "r")[0]["harness_commit"] == "abc"
