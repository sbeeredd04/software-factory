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


def test_a_factory_begin_call_counts_as_loop_ran():
    call = json.dumps({"type": "tool_use", "name": "Bash", "input": {"command": "factory begin t1 --session s --ask fix"}})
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


def test_phase1_dry_run_resolves_the_fifteen_tasks_and_spends_nothing(capsys, tmp_path):
    import run_phase1
    config = tmp_path / "config"
    config.write_text("CONFIG_NFT_FIB_INET=y\n")
    code = run_phase1.main(["--dry-run", "--kernel-config", str(config)])
    out = capsys.readouterr().out
    assert code == 0
    assert "phase1 tasks: 15" in out
    assert "arms: baseline factory" in out
    assert "bash_default_timeout_ms: 1500000" in out
    assert "network: locked" in out
    assert "running cost: $0.00 (dry-run, no trial started)" in out
    assert "cost_cap_usd: 30.00" in out
    assert out.count("harbor run") == 30
    assert "instance_ansible__ansible-de5858" in out
    assert "instance_internetarchive__openlibrary-0dc5b2" in out


def test_phase1_dry_run_logs_when_the_kernel_cannot_lock(capsys, tmp_path):
    import run_phase1
    config = tmp_path / "config"
    config.write_text("# CONFIG_NFT_FIB_INET is not set\n")
    code = run_phase1.main(["--dry-run", "--kernel-config", str(config)])
    out = capsys.readouterr().out
    assert code == 0
    assert "network: matched-command-log" in out
    assert "phase1_exit: false" in out
    assert "not the phase 1 exit" in out


def test_phase1_short_ids_each_match_one_catalog_id():
    import run_phase1
    catalog = run_phase1.read_catalog(run_phase1.CATALOG)
    resolved = run_phase1.resolve_ids(list(run_phase1.SHORT_IDS), catalog)
    assert len(resolved) == 15 and len(set(resolved)) == 15


def test_nft_fib_inet_requires_the_option():
    import run_phase1
    assert run_phase1.nft_fib_inet("CONFIG_NFT_FIB_INET=y\n") is True
    assert run_phase1.nft_fib_inet("CONFIG_NFT_FIB_INET=m\n") is True
    assert run_phase1.nft_fib_inet("# CONFIG_NFT_FIB_INET is not set\n") is False
    assert run_phase1.nft_fib_inet(None) is False


def test_native_amd64_follows_the_host_machine():
    import run_phase1
    assert run_phase1.docker_platform("x86_64") == ("linux/amd64", True)
    assert run_phase1.docker_platform("aarch64") == ("linux/arm64", False)


def test_trial_cost_reads_the_result_event(tmp_path):
    import run_phase1
    job = tmp_path / "baseline__t"
    _trial(job, "t__a", 1.0)
    spend = run_phase1.read_job_spend(job)
    assert spend["unknown"] is False and spend["charged"] == 0.5


def test_agent_timeout_with_no_cost_is_not_tallied_as_zero(tmp_path):
    import run_phase1
    job = tmp_path / "factory__t"
    _trial(job, "t__a", 0.0, exception={"exception_type": "AgentTimeoutError", "policy": {"has_valid_reward": True}})
    transcript = job / "t__a" / "agent" / "claude-code.txt"
    transcript.write_text(json.dumps({"type": "result", "total_cost_usd": 0, "usage": {}}) + "\n")
    spend = run_phase1.read_job_spend(job)
    assert spend["unknown"] is True and spend["usd"] is None
    assert spend["charged"] == run_phase1.PLAUSIBLE_TRIAL_USD


def test_agent_timeout_keeps_a_reported_cost(tmp_path):
    import run_phase1
    job = tmp_path / "factory__t"
    _trial(job, "t__a", 0.0, exception={"exception_type": "AgentTimeoutError"})
    spend = run_phase1.read_job_spend(job)
    assert spend["unknown"] is False and spend["charged"] == 0.5


def test_cost_cap_stops_before_a_trial_that_could_pass_it():
    import run_phase1
    assert run_phase1.can_afford(28.0, 30.0) is True
    assert run_phase1.can_afford(28.01, 30.0) is False


def test_api_key_stays_unset_and_the_token_is_not_in_the_log():
    import run_phase1
    token = "oauth-token-value"
    key = "api-key-value"
    child = run_phase1.harbor_child_env({
        "PATH": "/usr/bin",
        "CLAUDE_CODE_OAUTH_TOKEN": token,
        "ANTHROPIC_API_KEY": key,
    })
    assert "ANTHROPIC_API_KEY" not in child
    assert child["CLAUDE_CODE_OAUTH_TOKEN"] == token
    names = run_phase1.redacted_env_names(child)
    assert token not in names and key not in names
    assert "CLAUDE_CODE_OAUTH_TOKEN" in names


def test_dry_run_does_not_resolve_dns_or_print_auth(capsys, monkeypatch, tmp_path):
    import run_phase1
    monkeypatch.setenv("CLAUDE_CODE_OAUTH_TOKEN", "oauth-token-value")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "api-key-value")

    def boom(*_args, **_kwargs):
        raise AssertionError("dry-run resolved a host")

    monkeypatch.setattr(run_phase1.socket, "getaddrinfo", boom)
    config = tmp_path / "config"
    config.write_text("CONFIG_NFT_FIB_INET=y\n")
    code = run_phase1.main(["--dry-run", "--ids", "ansible-40ade1", "--kernel-config", str(config)])
    out = capsys.readouterr().out
    assert code == 0
    assert "network: locked" in out
    assert "--allow-agent-host api.anthropic.com" in out
    assert out.count("harbor run") == 2
    assert "ansible-40ade1" in out
    assert "oauth-token-value" not in out and "api-key-value" not in out


def test_hosts_pin_replaces_only_the_api_line(tmp_path):
    import harness
    hosts = tmp_path / "hosts"
    hosts.write_text("127.0.0.1 localhost\n9.9.9.9 api.anthropic.com\n")
    entries = harness.hosts_entries(["1.2.3.4", "1.2.3.4"])
    assert entries == ["1.2.3.4 api.anthropic.com"]
    command = harness.pin_hosts_command(entries).replace("/etc/hosts", str(hosts))
    subprocess.run(["sh", "-c", command], check=True)
    text = hosts.read_text()
    assert "127.0.0.1 localhost" in text
    assert "9.9.9.9" not in text
    assert text.strip().endswith("1.2.3.4 api.anthropic.com")


def test_resolve_host_ips_prefers_ipv4(monkeypatch):
    import run_phase1
    import socket

    def fake(*_args, **_kwargs):
        return [
            (socket.AF_INET6, socket.SOCK_STREAM, 6, "", ("2606:4700::1", 443, 0, 0)),
            (socket.AF_INET, socket.SOCK_STREAM, 6, "", ("1.2.3.4", 443)),
        ]

    monkeypatch.setattr(run_phase1.socket, "getaddrinfo", fake)
    assert run_phase1.resolve_host_ips() == ["1.2.3.4"]


def test_harness_env_is_the_same_shape_for_both_arms():
    import harness
    env = harness.claude_env({"ANTHROPIC_API_KEY": "present"}, "/logs/sessions")
    assert env["CLAUDE_CODE_DISABLE_BACKGROUND_TASKS"] == "1"
    assert env["BASH_DEFAULT_TIMEOUT_MS"] == "1500000"
    assert env["BASH_MAX_TIMEOUT_MS"] == "1500000"
    assert env["FACTORY_STOP_LOG"].endswith("factory-stop-hook.jsonl")
    settings = harness.merge_stop_hook({})
    harness.merge_stop_hook(settings)
    assert len(settings["hooks"]["Stop"]) == 1


def _bench_arms(tmp_path, monkeypatch, extra_env):
    pytest.importorskip("harbor")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "placeholder-not-a-key")
    import arms
    return [
        cls(logs_dir=tmp_path / cls.arm(), model_name="anthropic/claude-sonnet-5-5", extra_env=dict(extra_env))
        for cls in (arms.BaselineClaude, arms.FactoryClaude, arms.PstackClaude)
    ]


def test_every_arm_carries_the_bench_env_in_extra_env(tmp_path, monkeypatch):
    # Harbor's ClaudeCode.run() drops env given to the harness's own exec calls; Trial scopes
    # only the agent's extra_env over the main `claude` call. quality3-r1 lost these values.
    import harness
    agents = _bench_arms(tmp_path, monkeypatch, {"FACTORY_UNATTENDED": "1"})
    expected = {**harness.bench_env(), "FACTORY_UNATTENDED": "1"}
    assert [{k: a.extra_env.get(k) for k in expected} for a in agents] == [expected] * 3


def test_a_value_given_with_ae_overrides_the_bench_env(tmp_path, monkeypatch):
    agents = _bench_arms(tmp_path, monkeypatch, {"BASH_DEFAULT_TIMEOUT_MS": "200000"})
    assert {a.extra_env["BASH_DEFAULT_TIMEOUT_MS"] for a in agents} == {"200000"}


def test_env_line_flags_trials_that_ran_without_the_bench_settings(tmp_path):
    import summarize
    stream = tmp_path / "claude-code.txt"
    stream.write_text('{"x": "Command did not complete within its 120s timeout and was moved to the background"}\n')
    rows = [
        {"arm": "baseline", "env_proven": True, "moved_to_background": 0},
        {"arm": "baseline", "env_proven": False, "moved_to_background": summarize.moved_to_background(stream)},
    ]
    assert "baseline 1/2 proven, 1 with a command moved to the background" in summarize.env_line(rows)


def _bash(tool_id: str, command: str) -> dict:
    return {"type": "assistant", "message": {"content": [
        {"type": "tool_use", "id": tool_id, "name": "Bash", "input": {"command": command}}]}}


def _result(tool_id: str, text: str) -> dict:
    return {"type": "user", "message": {"content": [
        {"type": "tool_result", "tool_use_id": tool_id, "content": [{"type": "text", "text": text}]}]}}


def test_verify_reads_counts_cuts_rereads_and_wrong_phase():
    events = [
        _bash("a", "git commit -m x; factory verify t --session s 2>&1 | head -30"),
        _result("a", '{"escalated": false'),
        _bash("b", "factory verify t --session s 2>&1 | sed -n 30,60p"),
        _result("b", '{"error": {"code": "wrong_phase"}}'),
        {"type": "assistant", "message": {"content": [{"type": "tool_use", "id": "c", "name": "Edit", "input": {}}]}},
        _bash("d", "factory verify t --session s"),
    ]
    assert summarize.verify_reads(events) == {
        "verify_calls": 3, "verify_cut": 2, "verify_wrong_phase": 1, "verify_rerun_unchanged": 1,
    }


def _opts(**kw):
    import argparse
    base = dict(model="anthropic/claude-sonnet-5-5", trials=1, timeout_multiplier=1.0,
                claude_version=run_swe_pro.PROTOCOL_CLAUDE_VERSION)
    return argparse.Namespace(**{**base, **kw})


def test_launcher_pins_the_protocol_claude_version_by_default(tmp_path):
    cmd = run_swe_pro.harbor_cmd(tmp_path / "task-1", "factory", _opts(), tmp_path)
    assert f"version={run_swe_pro.PROTOCOL_CLAUDE_VERSION}" in cmd


def test_launcher_floats_only_when_asked(tmp_path):
    cmd = run_swe_pro.harbor_cmd(tmp_path / "task-1", "factory", _opts(claude_version="latest"), tmp_path)
    assert not any(part.startswith("version=") for part in cmd)
