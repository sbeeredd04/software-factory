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
