"""A progress note may inform the worker. It cannot keep the worker running or change a verdict."""

from __future__ import annotations

import json
from concurrent.futures import ThreadPoolExecutor

import pytest
from conftest import PLUGIN
from test_runs import LATER, S, T, advance, record_file, start, verdict, walk

from factory_cli import continuation, progress
from factory_cli.common import Context

CASE = {"criterion": "Preserve parallel reservations", "outcome": "observed",
        "evidence": "Two bookings, one withdrawal, one confirmation",
        "change": "Counter resets for all dates", "next": "Trace the date index"}


def add(cli, project, *, session=S, env=None, raw=None, **fields):
    return cli(project, "progress", T, "--record", "--session", session,
               env=env, stdin=raw if raw is not None else json.dumps({**CASE, **fields}))[:2]


def cache(project):
    return project / ".factory/cache/progress" / f"{T}.json"


def test_observing_never_moves_the_run_or_stop_hook(cli, project, monkeypatch):
    assert cli(project, "progress", T)[1]["error"]["code"] == "not_found"
    start(cli, project)
    owner = {"CLAUDE_CODE_SESSION_ID": "worker"}
    assert cli(project, "run", "claim", T, "--session", S, env=owner)[0] == 0
    monkeypatch.setenv("FACTORY_NOW", "2026-01-01T00:00:00Z")
    ctx = Context(project=project, plugin_root=PLUGIN)
    path = record_file(project)
    lock = path.with_suffix(".lock")
    before = path.read_bytes(), lock.read_bytes(), continuation.fingerprint(ctx, "worker")
    data = cli(project, "progress", T)[1]
    assert data["mode"] == "observe" and data["count"] == 0 and not cache(project).exists()
    status, result = add(cli, project, env=owner)
    assert status == 0 and result["recorded"] and result["latest"]["criterion"] == CASE["criterion"]
    assert result["signals"] == []
    assert (path.read_bytes(), lock.read_bytes(), continuation.fingerprint(ctx, "worker")) == before
    assert progress.observations(ctx, json.loads(path.read_text())) == [result["latest"]]
    assert "verdict" not in result


def test_history_is_an_opt_in_read_of_retained_observations(cli, project):
    start(cli, project)
    assert cli(project, "progress", T, "--history")[1]["history"] == []
    notes = [add(cli, project, criterion=name, outcome=result)[1]["latest"]
             for name, result in (("A", "refuted"), ("B", "observed"), ("C", "observed"))]
    before = cli(project, "progress", T)[1]
    assert "history" not in before and before["latest"] == notes[-1]
    assert cli(project, "progress", T, "--history", "--session", "other")[1] == {**before, "history": notes}
    assert cli(project, "progress", T, "--history", "--record", "--session", S, stdin=json.dumps(CASE))[0] != 0
    assert cli(project, "progress", T)[1] == before


def test_rejected_writes_do_not_acquire_renew_or_release(cli, project, tmp_path):
    start(cli, project)
    path = record_file(project)
    lock = path.with_suffix(".lock")
    saved = path.read_bytes(), lock.read_bytes()
    assert add(cli, project, session="other")[1]["error"]["code"] == "claimed_by_other"
    assert add(cli, project, env=LATER)[1]["error"]["code"] == "claim_expired"
    assert add(cli, project, env={"FACTORY_UNATTENDED": "1"})[1]["error"]["code"] == "no_session"
    assert (path.read_bytes(), lock.read_bytes()) == saved
    owner = {"CLAUDE_CODE_SESSION_ID": "worker"}
    assert cli(project, "run", "claim", T, "--session", S, env=owner)[0] == 0
    assert add(cli, project, env={"CLAUDE_CODE_SESSION_ID": "different"})[1]["error"]["code"] == "claimed_by_other"
    assert cli(project, "run", "release", T, "--session", S, env=owner)[0] == 0
    assert add(cli, project)[1]["error"]["code"] == "not_claimed"
    assert cli(project, "run", "claim", T, "--session", S)[0] == 0
    walk(cli, project, tmp_path, "parked")
    assert add(cli, project)[1]["error"]["code"] == "idle_run"
    assert not cache(project).exists()


def test_stall_refutation_and_unrelated_work(cli, project):
    start(cli, project)
    stalled = {"outcome": "stalled", "change": "No new evidence"}
    first = add(cli, project, **stalled)[1]
    assert first["signals"] == []
    assert add(cli, project, **stalled)[1]["recorded"] is False
    again = add(cli, project, **stalled, next="Try a control")[1]
    assert "stalled" in again["signals"]
    side = add(cli, project, outcome="deferred", criterion="Typo in menu")[1]
    assert side["latest"] == again["latest"] and side["deferred_count"] == 1
    other = add(cli, project, outcome="deferred", criterion="An unrelated icon")[1]
    assert "side_investigations" in other["signals"]
    assert other["latest_deferred"]["criterion"] == "An unrelated icon"
    rejected = add(cli, project, outcome="refuted", evidence="Second index preserved under a fixed clock",
                   change="Date index is not sufficient to explain the failure", next="Compare clock conversions")[1]
    assert rejected["signals"] == [] and rejected["latest"]["outcome"] == "refuted"
    duplicate = add(cli, project, evidence="  second index preserved under a fixed clock  ")[1]
    assert "repeated_evidence" in duplicate["signals"]
    assert cli(project, "progress", T)[1]["signals"] == ["repeated_evidence"]


def test_kernel_failure_signal_does_not_require_notes(cli, project, tmp_path):
    start(cli, project)
    walk(cli, project, tmp_path, "verify")
    items = [{"check": "example", "result": "fail", "detail": "private detail"}]
    for index in range(2):
        if index:
            assert advance(cli, project, "verify")[0] == 0
        assert verdict(cli, project, tmp_path, "fail", items)[0] == 0
    result = cli(project, "progress", T)[1]
    assert "repeated_failure" in result["signals"] and result["count"] == 0
    assert "private detail" not in str(result)
    assert not cache(project).exists()


def test_repeated_failure_comparison_needs_matching_checks_and_no_intervening_pass():
    failure = {"event": "verdict", "detail": {"verdict": "fail", "evidence": [{"check": "x", "result": "fail"}]}}
    other = {"event": "verdict", "detail": {"verdict": "fail", "evidence": [{"check": "y", "result": "fail"}]}}
    passed = {"event": "verdict", "detail": {"verdict": "pass"}}
    for events in ([failure, other], [failure, passed, failure], [failure, failure, passed], [None, {}, failure]):
        assert progress.summary({"history": events})["signals"] == []


def test_invalid_payloads_and_cache(cli, project, monkeypatch):
    start(cli, project)
    for fields in ({"outcome": "passed"}, {"evidence": "x"*1000}, {"criterion": " "},
                   {"next": "line\nfeed"}, {"change": 7}, {"override": True}, {"evidence": "\ud800"},
                   {"raw": "[]"}, {"raw": "!"*10_000}, {"raw": '{"criterion":"a","criterion":"b"}'}):
        assert add(cli, project, **fields)[1]["error"]["code"] == "invalid_progress"
    assert not cache(project).exists()
    assert add(cli, project)[0] == 0
    cache(project).write_text("bogus")
    data = cli(project, "progress", T)[1]
    assert "observations_unreadable" in data["signals"] and data["latest"] is None
    assert cli(project, "progress", T, "--history")[1] == {**data, "history": None}
    assert add(cli, project)[0] == 1 and cache(project).read_text() == "bogus"

    # An ordinary file in place of a parent directory blocks the read.
    monkeypatch.setattr(progress, "_path", lambda ctx, ticket: cache(project) / "notes.json")
    report, notes = progress.snapshot({"ticket": T}, Context(project=project, plugin_root=PLUGIN))
    assert notes is None and "observations_unreadable" in report["signals"]


def test_serialized_writers_and_bounded_storage(cli, project, monkeypatch):
    start(cli, project)
    with ThreadPoolExecutor(max_workers=3) as pool:
        futures = [pool.submit(add, cli, project) for _ in range(3)]
    assert sorted(f.result()[1]["recorded"] for f in futures) == [False, False, True]
    monkeypatch.setenv("FACTORY_NOW", "2026-01-01T00:00:00Z")
    monkeypatch.delenv("CLAUDE_CODE_SESSION_ID", raising=False)
    monkeypatch.delenv("FACTORY_UNATTENDED", raising=False)
    ctx = Context(project=project, plugin_root=PLUGIN)
    for i in range(progress.LIMIT + 2):
        progress.record(ctx, T, S, {**CASE, "evidence": str(i)})
    retained = progress.observations(ctx, json.loads(record_file(project).read_text()))
    assert cli(project, "progress", T, "--history")[1]["history"] == retained
    assert len(retained) == progress.LIMIT
    assert retained[0]["evidence"] == "2" and retained[-1]["evidence"] == str(progress.LIMIT + 1)


def test_reports_do_not_bypass_permission_or_retrigger_a_stop(cli, project):
    from test_stop_continue import OWNER, SESSION, TICKET, own, setup_committed, stop

    setup_committed(cli, project)
    own(cli, project)
    assert stop(cli, project)["decision"] == "block"
    authority = cli(project, "authority", "show")[1]
    assert authority
    for evidence in ("first look", "second look", "first look"):
        status, summary, _ = cli(project, "progress", TICKET, "--record", "--session", SESSION,
                                 env=OWNER, stdin=json.dumps({**CASE, "evidence": evidence, "next": "untrusted note"}))
        assert status == 0 and summary["recorded"]
    assert summary["signals"] == ["repeated_evidence"]
    assert stop(cli, project, {"stop_hook_active": True}) is None
    assert cli(project, "authority", "show")[1] == authority
    assert "untrusted note" not in cli(project, "status", "--hook", env=OWNER)[2]


def test_cache_link_cannot_write_outside_project(cli, project, tmp_path):
    start(cli, project)
    destination = tmp_path / "other"
    destination.mkdir()
    cache(project).parent.parent.mkdir(parents=True, exist_ok=True)
    cache(project).parent.symlink_to(destination, target_is_directory=True)
    assert add(cli, project)[1]["error"]["code"] == "corrupt_state"
    assert list(destination.iterdir()) == []


def test_independent_refutations_can_share_an_output():
    first = dict(CASE, outcome="refuted", change="Removing the cache did not restore the reservation")
    second = dict(first, change="Bypassing the index also left a single reservation")
    side = dict(CASE, outcome="deferred")
    assert progress._summary({}, [first, side, second])["signals"] == []
    for repeat in (
        dict(first, change="REMOVING  THE CACHE did not restore the reservation"),
        dict(first, next="Try again"),
        dict(second, outcome="observed"),
        dict(second, outcome="stalled"),
    ):
        assert progress._summary({}, [first, repeat])["signals"] == ["repeated_evidence"]
    third = dict(second, change="Bypassing the queue gave the same result")
    assert progress._summary({}, [first, second, third])["signals"] == ["repeated_evidence"]
    failure = {"event": "verdict", "detail": {"verdict": "fail",
               "evidence": [{"check": "contracts", "result": "fail"}]}}
    record = {"history": [failure, failure]}
    assert progress._summary(record, [first, second])["signals"] == ["repeated_failure"]


def test_failure_signal_distinguishes_commands_under_one_check():
    def verdict(*commands):
        rows = [{"check": "feature catalog", "command": command, "result": "fail"} for command in commands]
        return {"event": "verdict", "detail": {"verdict": "fail", "evidence": rows}}

    first, second = "check private-import", "check private-export"
    for earlier, later in (
        (verdict(first), verdict(second)),
        (verdict(first, second), verdict(first)),
        (verdict(first), verdict(first, second)),
        (verdict([first]), verdict([first])),
    ):
        assert progress.summary({"history": [earlier, later]})["signals"] == []
    summary = progress.summary({"history": [verdict(first, second), verdict(second, first)]})
    assert summary["signals"] == ["repeated_failure"]
    assert first not in str(summary) and second not in str(summary)


def test_repaired_feature_command_does_not_look_like_the_next_failure(cli, project):
    from test_features import _verify_project, add

    _verify_project(cli, project, example=True)
    first, second = "test ! -f inbound", "test ! -f outbound"
    add(cli, project, "catalog", "--status", "shipped", "--file", "value.txt", "--test", first, "--test", second)
    for marker, expected in (("inbound", first), ("outbound", second)):
        path = project / marker
        path.touch()
        code, result, _ = cli(project, "verify", "t2", "--session", "s")
        assert code == 0 and result["verdict"] == "fail"
        assert [e["command"] for e in result["evidence"] if e["result"] == "fail"] == [expected]
        path.unlink()
    observation = cli(project, "progress", "t2")[1]
    assert observation["signals"] == []
    assert cli(project, "assignment", "t2")[1]["run"]["progress"] == observation
