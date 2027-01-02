"""Tests for `factory run` (ARCHITECTURE.md AD-8): records, claims, transitions, verdicts, tiers."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from conftest import git

from factory_cli import runs

T = "T-1"
S = "session-a"
LATER = {"FACTORY_NOW": "2026-01-01T02:00:00Z"}  # past the default 60-minute lease

# ARCHITECTURE.md AD-8 transitions table, written out so a change to runs.TRANSITIONS must be deliberate.
EXPECTED: dict[str, set[str]] = {
    "ground": {"intake", "plan"},
    "intake": {"plan", "parked"},
    "plan": {"build", "parked"},
    "build": {"verify", "parked"},
    "verify": {"integrate", "build", "parked"},
    "integrate": {"report", "ground", "build", "parked"},
    "report": {"done"},
    "parked": {"ground", "closed"},
    "done": set(),
    "closed": set(),
}

PATHS: dict[str, list[tuple[str, ...]]] = {
    "ground": [],
    "intake": [("intake",)],
    "plan": [("plan",)],
    "build": [("plan",), ("build",)],
    "verify": [("plan",), ("build",), ("verify",)],
    "integrate": [("plan",), ("build",), ("verify",), ("verdict", "pass")],
    "report": [("plan",), ("build",), ("verify",), ("verdict", "pass"), ("report",)],
    "done": [("plan",), ("build",), ("verify",), ("verdict", "pass"), ("report",), ("done",)],
    "parked": [("intake",), ("parked",)],
    "closed": [("intake",), ("parked",), ("closed",)],
}


def record_file(project: Path) -> Path:
    return project / ".factory" / "runs" / f"{T}.json"


def evidence(tmp_path: Path, items: list | None = None) -> str:
    path = tmp_path / "evidence.json"
    path.write_text(json.dumps(items if items is not None else [{"check": "tests", "ok": True}]))
    return str(path)


def start(cli, project: Path, *extra: str) -> dict:
    base = git(project, "rev-parse", "HEAD")  # a real commit: no pass is recorded for a patch git cannot read
    code, data, _ = cli(project, "run", "create", T, "--branch", "feat/x", "--base-sha", base, *extra)
    assert code == 0, data
    code, data, _ = cli(project, "run", "claim", T, "--session", S)
    assert code == 0, data
    return data


def advance(cli, project: Path, phase: str, session: str = S, env: dict | None = None):
    args = ["run", "advance", T, phase, "--session", session]
    if phase == "parked":
        args += ["--question", "Which scope?"]
    return cli(project, *args, env=env)


def verdict(cli, project: Path, tmp_path: Path, outcome: str, items: list | None = None):
    return cli(project, "run", "verdict", T, "--session", S, "--verdict", outcome,
               "--evidence-file", evidence(tmp_path, items))


def walk(cli, project: Path, tmp_path: Path, phase: str) -> None:
    for step in PATHS[phase]:
        if step[0] == "verdict":
            code, data, _ = verdict(cli, project, tmp_path, step[1])
        else:
            code, data, _ = advance(cli, project, step[0])
        assert code == 0, data


def test_create_record_shape(cli, project):
    start(cli, project)
    record = json.loads(record_file(project).read_text())
    assert record["phase"] == "ground" and record["schema"] == 1
    assert record["budget"] == {"max_attempts": 3}
    assert record["intent_version"] == 0
    assert [h["event"] for h in record["history"]] == ["created", "claimed"]
    assert set(record) == {"schema", "ticket", "phase", "branch", "base_sha", "intent_version",
                           "tier", "attempts", "budget", "question", "claim", "history"}


def test_create_twice_refused(cli, project):
    start(cli, project)
    code, data, _ = cli(project, "run", "create", T, "--branch", "b", "--base-sha", "s")
    assert code == 1 and data["error"]["code"] == "exists"


def test_create_takes_max_attempts_from_overrides(cli, project):
    (project / ".factory").mkdir()
    (project / ".factory" / "overrides.toml").write_text("[run]\nmax_attempts = 7\n")
    start(cli, project)
    assert json.loads(record_file(project).read_text())["budget"]["max_attempts"] == 7


def test_invalid_ticket_refused(cli, project):
    code, data, _ = cli(project, "run", "create", "../evil", "--branch", "b", "--base-sha", "s")
    assert code == 1 and data["error"]["code"] == "invalid_ticket"


def test_full_happy_path(cli, project, tmp_path):
    start(cli, project)
    walk(cli, project, tmp_path, "done")
    code, data, _ = cli(project, "run", "show", T)
    assert code == 0 and data["phase"] == "done"
    events = [h["event"] for h in data["history"]]
    assert events == ["created", "claimed", "advanced", "advanced", "advanced", "verdict", "advanced", "advanced"]
    assert data["history"][5]["detail"]["evidence"] == [{"check": "tests", "ok": True}]
    code, listing, _ = cli(project, "run", "list")
    assert code == 0 and [r["ticket"] for r in listing["runs"]] == [T]


def test_transitions_match_spine():
    assert set(runs.PHASES) == set(EXPECTED)
    assert {phase: set(targets) for phase, targets in runs.TRANSITIONS.items()} == EXPECTED


@pytest.mark.parametrize("phase", runs.PHASES)
def test_illegal_transitions_leave_state_identical(cli, project, tmp_path, phase):
    start(cli, project)
    walk(cli, project, tmp_path, phase)
    before = record_file(project).read_bytes()
    illegal = [p for p in runs.PHASES if p not in EXPECTED[phase] or phase == "verify"]
    for target in illegal:
        code, data, _ = advance(cli, project, target)
        assert code == 1, (phase, target, data)
        assert data["error"]["code"] in {"illegal_transition", "verdict_required"}
        assert record_file(project).read_bytes() == before


def test_parked_requires_question(cli, project, tmp_path):
    start(cli, project)
    walk(cli, project, tmp_path, "intake")
    before = record_file(project).read_bytes()
    code, data, _ = cli(project, "run", "advance", T, "parked", "--session", S)
    assert code == 1 and data["error"]["code"] == "question_required"
    assert record_file(project).read_bytes() == before


def test_leaving_parked_clears_question(cli, project, tmp_path):
    start(cli, project)
    walk(cli, project, tmp_path, "parked")
    assert json.loads(record_file(project).read_text())["question"] == "Which scope?"
    code, data, _ = advance(cli, project, "ground")
    assert code == 0 and data["question"] is None


def test_double_claim_refused(cli, project):
    start(cli, project)
    code, data, _ = cli(project, "run", "claim", T, "--session", "session-b")
    assert code == 1 and data["error"]["code"] == "claimed_by_other"


def test_lock_holds_session_and_lease(cli, project):
    start(cli, project)
    lock = json.loads((project / ".factory" / "runs" / f"{T}.lock").read_text())
    assert lock == {"session": S, "lease_until": "2026-01-01T01:00:00Z",
                    "worktree": str(project.resolve())}


def test_the_tracked_record_carries_no_checkout_path(cli, project):
    start(cli, project)
    record = json.loads(record_file(project).read_text())
    assert "worktree" not in record["claim"]


def test_expired_lease_taken_over(cli, project):
    start(cli, project)
    code, data, _ = cli(project, "run", "claim", T, "--session", "session-b", env=LATER)
    assert code == 0 and data["taken_over"] is True
    record = json.loads(record_file(project).read_text())
    assert record["history"][-1]["event"] == "taken_over"
    assert record["history"][-1]["detail"]["previous"] == S
    code, data, _ = advance(cli, project, "plan", session=S, env=LATER)
    assert code == 1 and data["error"]["code"] == "claimed_by_other"


def test_wrong_session_refused(cli, project):
    start(cli, project)
    before = record_file(project).read_bytes()
    code, data, _ = advance(cli, project, "plan", session="session-b")
    assert code == 1 and data["error"]["code"] == "claimed_by_other"
    assert record_file(project).read_bytes() == before


def test_unclaimed_write_refused(cli, project):
    start(cli, project)
    assert cli(project, "run", "release", T, "--session", S)[0] == 0
    code, data, _ = advance(cli, project, "plan")
    assert code == 1 and data["error"]["code"] == "not_claimed"


def test_release_by_other_refused(cli, project):
    start(cli, project)
    code, data, _ = cli(project, "run", "release", T, "--session", "session-b")
    assert code == 1 and data["error"]["code"] == "claimed_by_other"


def test_fail_with_budget_returns_to_build(cli, project, tmp_path):
    start(cli, project, "--max-attempts", "1")
    walk(cli, project, tmp_path, "verify")
    code, data, _ = verdict(cli, project, tmp_path, "fail")
    assert code == 0 and data["phase"] == "build" and data["attempts"] == 1


def test_budget_exhaustion_parks(cli, project, tmp_path):
    start(cli, project, "--max-attempts", "1")
    walk(cli, project, tmp_path, "verify")
    verdict(cli, project, tmp_path, "fail")
    advance(cli, project, "verify")
    code, data, _ = verdict(cli, project, tmp_path, "fail", [{"check": "tests", "ok": False}])
    assert code == 0 and data["phase"] == "parked" and data["attempts"] == 2
    assert "budget of 1" in data["question"]
    assert data["history"][-1]["detail"]["evidence"] == [{"check": "tests", "ok": False}]


def test_flaky_stays_in_verify(cli, project, tmp_path):
    start(cli, project)
    walk(cli, project, tmp_path, "verify")
    code, data, _ = verdict(cli, project, tmp_path, "flaky")
    assert code == 0 and data["phase"] == "verify" and data["history"][-1]["event"] == "rerun"


@pytest.mark.parametrize("outcome", ["environment", "mismatch"])
def test_environment_and_mismatch_park(cli, project, tmp_path, outcome):
    start(cli, project)
    walk(cli, project, tmp_path, "verify")
    code, data, _ = verdict(cli, project, tmp_path, outcome)
    assert code == 0 and data["phase"] == "parked" and outcome in data["question"]


def test_verdict_outside_verify_refused(cli, project, tmp_path):
    start(cli, project)
    before = record_file(project).read_bytes()
    code, data, _ = verdict(cli, project, tmp_path, "pass")
    assert code == 1 and data["error"]["code"] == "illegal_transition"
    assert record_file(project).read_bytes() == before


def test_evidence_must_be_a_list(cli, project, tmp_path):
    start(cli, project)
    walk(cli, project, tmp_path, "verify")
    bad = tmp_path / "bad.json"
    bad.write_text('{"not": "a list"}')
    code, data, _ = cli(project, "run", "verdict", T, "--session", S, "--verdict", "pass",
                        "--evidence-file", str(bad))
    assert code == 1 and data["error"]["code"] == "invalid_evidence"


def test_killed_run_resumes(cli, project, tmp_path):
    start(cli, project)
    walk(cli, project, tmp_path, "build")
    # A new process (a crashed session coming back) reloads the record and goes on.
    code, data, _ = cli(project, "run", "show", T)
    assert code == 0 and data["phase"] == "build"
    code, data, _ = advance(cli, project, "verify")
    assert code == 0 and data["phase"] == "verify"
    # After the lease lapses, a different session takes over and finishes the run.
    assert cli(project, "run", "claim", T, "--session", "session-b", env=LATER)[0] == 0
    code, data, _ = cli(project, "run", "verdict", T, "--session", "session-b", "--verdict", "pass",
                        "--evidence-file", evidence(tmp_path), env=LATER)
    assert code == 0 and data["phase"] == "integrate"


def test_raise_tier_never_lowers(cli, project):
    start(cli, project)
    code, data, _ = cli(project, "run", "raise-tier", T, "high", "--session", S)
    assert code == 0 and data["tier"] == "high"
    before = record_file(project).read_bytes()
    code, data, _ = cli(project, "run", "raise-tier", T, "low", "--session", S)
    assert code == 1 and data["error"]["code"] == "tier_lower"
    assert record_file(project).read_bytes() == before


def test_save_tier_stores_max(cli, project):
    from factory_cli.common import Context
    start(cli, project)
    ctx = Context(project=project, plugin_root=Path(runs.__file__).resolve().parent.parent)
    runs.save_tier(ctx, T, "medium", ["lines"])
    record = runs.save_tier(ctx, T, "low", [])
    assert record["tier"] == "medium" and record["history"][-1]["event"] == "tier"
    assert runs.load(ctx, "missing") is None


def test_create_reads_intent_version(cli, project):
    for text in ("use sqlite", "keep the CLI stdlib only"):
        code, data, _ = cli(project, "intent", "append", "--type", "decision", "--text", text, "--source", "developer")
        assert code == 0, data
    start(cli, project)
    assert json.loads(record_file(project).read_text())["intent_version"] == 2


def test_show_check_keeps_mixed_commands_and_omissions_without_raw_diagnostics(cli, project, tmp_path):
    start(cli, project)
    walk(cli, project, tmp_path, "verify")
    first = [{"check": "stock", "command": "stock west", "result": "fail", "detail": "private diagnostic"},
             {"check": "stock", "command": "stock east", "result": "pass"},
             {"check": "bench", "result": "pass"}, {"check": "bench", "command": None, "result": "pass"},
             {"check": "clock", "command": "private clock", "result": "pass"}]
    assert verdict(cli, project, tmp_path, "fail", first)[0] == 0
    assert advance(cli, project, "verify")[0] == 0
    assert verdict(cli, project, tmp_path, "pass", first[-1:])[0] == 0
    args = ("run", "show", T)
    old = cli(project, *args)[1]
    code, view, raw = cli(project, *args, "--check", "stock")
    assert code == 0, view
    assert "private" not in raw and "clock" not in raw
    assert view["ticket"] == T and view["check"] == "stock"
    assert view["created_at"] == old["history"][0]["at"]
    one, two = view["events"]
    assert one["results"] == [{"command": "stock west", "result": "fail"}, {"command": "stock east", "result": "pass"}]
    assert two["verdict"] == "pass" and two["results"] == []
    assert all(not row["results"] for row in cli(project, *args, "--check", "sto")[1]["events"])
    bench = cli(project, *args, "--check", "bench")[1]
    assert [row["command"] for row in bench["events"][0]["results"]] == ["", None]
    assert cli(project, *args)[1] == old


def test_show_check_selected_runs_match_single_reads_in_requested_order(cli, project, tmp_path):
    start(cli, project)
    walk(cli, project, tmp_path, "verify")
    assert verdict(cli, project, tmp_path, "fail", [{"check": "stock", "command": "count", "result": "fail"}])[0] == 0
    base = git(project, "rev-parse", "HEAD")
    assert cli(project, "run", "create", "T-2", "--branch", "feat/y", "--base-sha", base)[0] == 0
    show = ("run", "show")
    check = ("--check", "stock")
    first, second = [cli(project, *show, ticket, *check)[1] for ticket in (T, "T-2")]
    code, data, _ = cli(project, *show, "T-2", T, "T-2", *check)
    assert code == 0 and data == {"runs": [second, first, second]}
    for tail, reason in [(("T-2",), "invalid_check"), (("missing", *check), "not_found"),
                         (("../other", *check), "invalid_ticket")]:
        code, data, raw = cli(project, *show, T, *tail)
        assert code == 1 and data["error"]["code"] == reason
        assert "runs" not in data and "count" not in raw


def test_show_check_stops_on_corrupt_selected_record(monkeypatch):
    from argparse import Namespace
    from factory_cli.common import FactoryError

    reads = []

    def load(ctx, ticket):
        reads.append(ticket)
        return {"ticket": T, "history": []}

    monkeypatch.setattr(runs, "load", load)
    args = Namespace(ticket=T, others=["T-2", "T-3"], check="stock")
    with pytest.raises(FactoryError) as err:
        runs._show(args, None)
    assert err.value.code == "corrupt_json"
    assert reads == [T, "T-2"]


def test_show_check_does_not_attribute_another_tickets_history_to_this_one(monkeypatch):
    from argparse import Namespace
    from factory_cli.common import FactoryError

    args = Namespace(ticket=T, check="stock")
    records = [{"ticket": "other", "history": []},
               {"ticket": T, "history": [{"event": "verdict", "detail": {"evidence": "broken"}}]}]
    for bad in records:
        monkeypatch.setattr(runs, "load", lambda *_: bad)
        with pytest.raises(FactoryError) as err:
            runs._show(args, None)
        assert err.value.code == "corrupt_json"


def test_show_check_reads_the_reader_result_from_kernel_verification(cli, project):
    from test_features import _verify_project, add

    _verify_project(cli, project, example=True)
    add(cli, project, "label", "--status", "shipped", "--file", "value.txt", "--test", "grep -qx new value.txt")
    code, outcome, _ = cli(project, "verify", "t2", "--session", "s")
    assert code == 0 and outcome["verdict"] == "pass"
    code, view, _ = cli(project, "run", "show", "t2", "--check", "feature label")
    assert code == 0
    event, = view["events"]
    assert event["event"] == "verdict" and event["verdict"] == "pass"
    assert event["results"] == [{"command": "grep -qx new value.txt", "result": "pass"}]


def test_show_check_recovers_only_the_frozen_gap_on_its_own_verdict(monkeypatch):
    missing = f".factory/tickets/{T}/examples/accept-offline.py"
    seen = f".factory/tickets/{T}/examples/accept-control.py"
    pair = {"check": missing, "command": "private check", "result": "skipped", "detail": "private diagnostic"}
    held = {**pair, "check": seen, "passed_both": True}
    claim = {"check": "same-behaviour", "command": "", "result": "skipped", "unconfirmed_examples": 1}
    rows = [pair, held, {**pair, "check": "test"}, {**pair, "command": "", "check": missing + ".retired"}, claim]
    history = [{"event": "verdict", "detail": {"verdict": "pass", "kernel_checks": True, "evidence": entries}}
               for entries in [rows, [held, {"check": "same-behaviour", "command": "", "result": "skipped"}]]]
    monkeypatch.setattr(runs, "load", lambda *_: {"ticket": T, "history": history})
    first, last = runs._show_one(None, T, "same-behaviour")["events"]
    assert first["unconfirmed_examples"] == [missing] and "unconfirmed_examples" not in last
    assert "private" not in json.dumps(first) and "accept-control" not in json.dumps(first)
    assert runs._show_one(None, T, seen)["events"][0]["results"][0]["passed_both"] is True
    assert runs._show_one(None, T, missing)["events"][0]["results"] == [
        {"command": "private check", "result": "skipped"}]
    assert "unconfirmed_examples" not in runs._show_one(None, T, "test")["events"][0]


@pytest.mark.parametrize("source,total,path", [
    (False, 1, "accept-a.py"), (True, 2, "accept-a.py"), (True, True, "accept-a.py"),
    (True, 1, "../accept-a.py"), (True, 1, "/outside"), (True, 1, "bad\nname"),
])
def test_show_check_never_guesses_missing_examples(monkeypatch, source, total, path):
    rows = [{"check": f".factory/tickets/{T}/examples/{path}", "command": "private", "result": "skipped"},
            {"check": "same-behaviour", "result": "skipped", "unconfirmed_examples": total}]
    data = {"verdict": "pass", "kernel_checks": source, "evidence": rows}
    monkeypatch.setattr(runs, "load", lambda *_: {"ticket": T, "history": [{"event": "verdict", "detail": data}]})
    event, = runs._show_one(None, T, "same-behaviour")["events"]
    assert "unconfirmed_examples" not in event


@pytest.mark.parametrize("path,command", [("helper.py", "run"), ("accept-x", 2), ("accept-x", "  ")])
def test_saved_comparison_never_points_to_unverified_rows(monkeypatch, path, command):
    from factory_cli import work_status

    rows = [{"check": f".factory/tickets/{T}/examples/{path}", "command": command, "result": "skipped"},
            {"check": "same-behaviour", "result": "skipped", "unconfirmed_examples": 1}]
    detail = {"verdict": "pass", "kernel_checks": True, "evidence": rows}
    record = {"ticket": T, "history": [{"event": "verdict", "detail": detail}]}
    monkeypatch.setattr(runs, "load", lambda *_: record)
    event, = runs._show_one(None, T, "same-behaviour")["events"]
    assert "unconfirmed_examples" not in event
    assert "unconfirmed_examples" not in work_status._last_verdict(record)


def test_changed_test_names_belong_only_to_their_own_kernel_pass(monkeypatch):
    names = ["test_owner.py", "test_return.py"]
    entry = {"check": "change-test", "command": "wrapper", "result": "pass", "detail": "private output"}
    detail = {"from": "verify", "kernel_checks": True, "verdict": "pass", "evidence": [entry],
              "binding": {"head": "old", "checks": {"paths": names}}, "unconfirmed_change_tests": names[:1]}
    next_pass = {**detail, "unconfirmed_change_tests": names[1:]}
    legacy = {key: value for key, value in detail.items() if key != "unconfirmed_change_tests"}
    rows = [{"event": "verdict", "detail": d} for d in (legacy, detail, next_pass)]
    monkeypatch.setattr(runs, "load", lambda *_: {"ticket": T, "history": rows})
    a, b, c = runs._show_one(None, T, "change-test")["events"]
    assert "unconfirmed_change_tests" not in a
    assert b["unconfirmed_change_tests"] == names[:1] and c["unconfirmed_change_tests"] == names[1:]
    assert "private output" not in json.dumps(b)
    for fields in ({"kernel_checks": False}, {"verdict": "fail"}, {"binding": {}}, {"evidence": []},
                   {"evidence": [{**entry, "result": "skipped"}]}, {"unconfirmed_change_tests": names[0]},
                   {"unconfirmed_change_tests": [names[0], "unrelated.py"]}):
        assert not runs.unconfirmed_change_tests({**detail, **fields})
    for paths in ([None], [{}], ["a", "a"], ["/absolute"], ["bad\x00path"], ["test/../conflict"], ["."], ["dir//file"]):
        assert not runs.unconfirmed_change_tests({**detail, "unconfirmed_change_tests": paths,
                                                  "binding": {"checks": {"paths": paths}}})


def test_private_changed_test_names_round_trip_unusual_bound_paths():
    paths = ["test_regular.py", "test_line\nbreak.py", "test_back\\slash.py"]
    row = {"check": "change-test", "command": "make test", "result": "skipped", "passed_both": True}
    detail = {"kernel_checks": True, "verdict": "pass", "binding": {"checks": {"paths": paths}},
              "unconfirmed_change_tests": paths, "evidence": [row]}
    assert runs.unconfirmed_change_tests(json.loads(json.dumps(detail))) == paths
    for command in (None, "", " ", False, ["wrapper"]):
        assert not runs.unconfirmed_change_tests({**detail, "evidence": [{**row, "command": command}]})


def test_frozen_counts_belong_to_the_recorded_revision_and_comparison(monkeypatch):
    pair = {"check": f".factory/tickets/{T}/examples/accept-offline.py", "command": "private runner",
            "result": "skipped", "passed_both": True, "skipped": 2, "base_skipped": 1}
    claim = {"check": "same-behaviour", "command": "", "result": "skipped"}
    rows = [pair, claim, {**pair, "command": ""}, {**pair, "check": "change-test"},
            {**pair, "check": ".factory/tickets/other/examples/accept-old.py"},
            {**pair, "base_skipped": -3, "skipped": True}]
    detail = {"verdict": "pass", "kernel_checks": True, "evidence": rows}
    history = [{"event": "verdict", "detail": d} for d in
               [detail, {**detail, "kernel_checks": False}, {**detail, "evidence": [claim]}]]
    monkeypatch.setattr(runs, "load", lambda *_: {"ticket": T, "history": history})
    view = runs._show_one(None, T, "same-behaviour")
    first, manual, last = view["events"]
    assert first["example_skips"] == 2 and first["base_example_skips"] == 1
    assert all("example_skips" not in event and "base_example_skips" not in event for event in (manual, last))
    assert "private runner" not in str(view)
