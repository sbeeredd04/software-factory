"""Tests for the SWE-bench Pro harness helpers that run on the host (no Harbor needed)."""
from __future__ import annotations

import json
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


def _trial(job: Path, name: str, reward: float, arm_meta: dict | None = None) -> None:
    trial = job / name
    (trial / "agent").mkdir(parents=True)
    (trial / "regrade").mkdir()
    (trial / "verifier").mkdir()
    (trial / "config.json").write_text("{}")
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
