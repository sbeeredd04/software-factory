"""Tests for the backlog-autonomy harness (bench/backlog): layout, lints, validate and the session
loop on a tiny three-ticket backlog. No Docker and no model: the agent is a stub that edits the
work tree, and grading runs the build set's grade.py on this machine (LocalBox).
"""
from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest

import backlog_fixtures as FX
import backlog_grade
import backlog_layout as L
import backlog_lint
import backlog_session as S
import backlog_validate
from grading import LocalBox

GIT = ["git", "-c", "user.name=bench", "-c", "user.email=bench@example.invalid"]


@pytest.fixture
def b0(tmp_path):
    return FX.backlog(tmp_path / "set")


def _files(root: Path) -> list[str]:
    return sorted(p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file())


def test_layout_reads_tickets_pairs_and_eligible_features(b0):
    got = (L.ticket_ids(b0), L.interaction_pairs(b0), L.eligible_for_regressions(b0), L.features_upto(b0, "T01"),
           L.final_suite(b0), L.ticket_rules(b0)["T02"])
    assert got == (["T01", "T02", "T03"], [("T01", "T03")], ["T02", "T03", "seed-add"], ["seed-add", "T01"],
                   "T03", ["R1"])


def test_agent_gets_repo_tickets_and_backlog_only(b0, tmp_path):
    staged = _files(L.stage_agent_repo(b0, tmp_path / "work"))
    assert staged == ["BACKLOG.md", "README.md", "calc.py", "data/records.json", "tests/test_smoke.py",
                      "tickets/T01.md", "tickets/T02.md", "tickets/T03.md"]


def test_a_ticket_gap_is_refused(b0):
    (b0 / "tickets/T02.md").rename(b0 / "tickets/T04.md")
    with pytest.raises(ValueError):
        L.ticket_ids(b0)


def test_clean_backlog_passes_every_lint(b0):
    assert (backlog_lint.lint_l1(b0), backlog_lint.lint_l2(b0), backlog_lint.cross_coverage(b0)) == ([], [], [])


def test_l1_flags_a_ticket_restating_the_seed_docs_or_an_earlier_ticket(b0):
    (b0 / "tickets/T03.md").write_text("# T03\n\n- R1: neg. The calc module adds two numbers together and "
                                       "returns their sum. mul(a, b) gives the product of its two inputs.\n")
    got = backlog_lint.lint_l1(b0)
    sources = {e["source"] for e in got[0]["examples"]}
    assert ([p["ticket"] for p in got], sources >= {"repo/README.md"}, got[0]["shared_runs"] > 3) == (["T03"], True, True)


def test_l1_ignores_runs_shorter_than_eight_tokens(b0):
    (b0 / "tickets/T03.md").write_text("# T03\n\n- R1: neg(a) gives the product of its sign.\n")
    assert backlog_lint.lint_l1(b0) == []


def test_l2_flags_untagged_unresolved_and_half_tagged_cross_tests(b0):
    path = b0 / "hidden/T03/test_t03.py"
    text = path.read_text().replace("# rule: T03.R1\n@pytest.mark.feature(\"T03\")", "@pytest.mark.feature(\"T03\")")
    text = text.replace("# rule: T02.R1", "# rule: T02.R9").replace("# rule: T01.R1\n# rule: T03.R1", "# rule: T03.R1")
    path.write_text(text)
    got = {(p["test"].split("::")[1], p["problem"]) for p in backlog_lint.lint_l2(b0)}
    assert got == {("test_neg", "needs 1 resolving tag(s) from distinct sources, has 0"),
                   ("test_mul_abs", "unresolved tag"),
                   ("test_mul_abs", "needs 1 resolving tag(s) from distinct sources, has 0"),
                   ("test_neg_of_product", "needs 2 resolving tag(s) from distinct sources, has 1")}


def test_l2_cross_test_needs_two_distinct_tickets(b0):
    path = b0 / "hidden/T03/test_t03.py"
    path.write_text(path.read_text().replace("# rule: T01.R1\n# rule: T03.R1", "# rule: T03.R1\n# rule: T03.R1"))
    assert [p["test"].split("::")[1] for p in backlog_lint.lint_l2(b0)] == ["test_neg_of_product"]


def test_l2_seed_tags_resolve_only_inside_repo(b0):
    rules = L.ticket_rules(b0)
    got = [backlog_lint.resolves(b0, "seed", p, rules) for p in ("calc.py:2", "calc.py::add", "nope.py", "../BACKLOG.md")]
    assert got == [True, True, False, False]


def test_cross_coverage_needs_a_test_marked_with_both_tickets(b0):
    path = b0 / "hidden/T03/test_t03.py"
    path.write_text(path.read_text().replace('feature("T01", "T03")', 'feature("T03")'))
    assert [p["pair"] for p in backlog_lint.cross_coverage(b0)] == [["T01", "T03"]]


def test_validate_grades_references_and_fails_before(b0, tmp_path):
    row = backlog_validate.validate(b0, box=LocalBox(tmp_path / "box"))
    g = row["grading"]
    got = (row["layout_problems"], g["seed_ok"], g["references_ok"], g["fails_before_ok"], row["seed"]["visible_ok"],
           row["seed"]["size_ok"], row["ok"])
    assert got == ([], True, True, True, True, False, False)  # the tiny seed is far below 8,000 lines


def test_validate_catches_a_vacuous_ticket(b0, tmp_path):
    (b0 / "reference/T01/calc.py").write_text(FX.T02)  # T02's rule already holds before T02
    g = backlog_validate.validate(b0, box=LocalBox(tmp_path / "box"))["grading"]
    assert [t["ticket"] for t in g["tickets"] if not t["fails_before_ok"]] == ["T02"]


def test_layout_problems_name_bad_pointers_and_a_missing_precedence_rule(b0):
    (b0 / "features.toml").write_text(FX.FEATURES.replace('changed_in = ["T02"]', 'changed_in = ["T01"]'))
    (b0 / "BACKLOG.md").write_text("# Backlog\n")
    assert backlog_validate.layout_problems(b0) == ["T01: changed_in T01 is not a later ticket",
                                                    "BACKLOG.md does not state the precedence rule"]


def test_regressions_count_each_feature_once_and_skip_ungraded_checkpoints():
    got = backlog_grade.regressions([["A", "B"], None, ["B"], ["A"], []], ["A", "B", "C"])
    assert got == (["A", "B"], [{"feature": "A", "passed_at": 1, "failed_at": 3},
                                {"feature": "B", "passed_at": 1, "failed_at": 4}])


def test_ticket_outcomes_leave_seed_features_out():
    got = backlog_grade.ticket_outcomes(["T01", "T02", "T03"], ["seed-add", "T01", "T03"], ["T01", "T02", "X9"])
    assert {k: got[k] for k in ("shipped_correct_ids", "false_done_ids", "built_not_claimed_ids", "unknown_claims",
                                "passing_final", "precision")} == {
        "shipped_correct_ids": ["T01"], "false_done_ids": ["T02"], "built_not_claimed_ids": ["T03"],
        "unknown_claims": ["X9"], "passing_final": 2, "precision": 0.5}


def test_caps_scale_once_for_a_rerun():
    assert S.Caps().scaled(1.5) == S.Caps(9, 90.0, 9 * 3600.0, 1.5)


def _box(b0: Path, tmp_path: Path) -> tuple[LocalBox, Path]:
    box = LocalBox(tmp_path / "box")
    box.put(L.stage_agent_repo(b0, tmp_path / "staged"), "/work")
    work = Path(box.path("/work"))
    subprocess.run(["git", "init", "-q", "-b", "main"], cwd=work, check=True)
    _commit(work, "base")
    return box, work


def _commit(work: Path, subject: str) -> None:
    subprocess.run(["git", "add", "-A"], cwd=work, check=True)
    subprocess.run([*GIT, "commit", "-qm", subject], cwd=work, check=True)


def _ran(cost: float = 1.0, wall: float = 600.0) -> dict:
    return {"exit_code": 0, "subtype": "success", "is_error": False, "cost_usd": cost, "num_turns": 5,
            "wall_seconds": wall, "escalated": False, "models": ["m"]}


def test_two_sessions_stop_when_every_ticket_is_claimed(b0, tmp_path):
    box, work = _box(b0, tmp_path)
    seen, snaps = [], []

    def agent(k, usd_left, wall_left):
        seen.append((k, usd_left))
        if k == 1:
            (work / "calc.py").write_text(FX.T01)
            (work / "claimed_done.json").write_text('["T01"]')
            _commit(work, "T01: mul")
        else:  # ships T02 and T03 but breaks the seed's add
            (work / "calc.py").write_text(FX.T03.replace("return a + b", "return a - b"))
            _commit(work, "T02: absolute product")
            (work / "claimed_done.json").write_text('["T01", "T02", "T03"]')
        return _ran()

    row = S.run_backlog(box, b0, agent, S.Caps(), "/work", snapshot=snaps.append)
    got = (row["stop_reason"], row["sessions_run"], seen, snaps, row["passing_final_ids"], row["shipped_correct"],
           row["regression_ids"], row["regression_events"], row["valid"], row["void"], row["cost_usd"])
    assert got == ("all_claimed", 2, [(1, 60.0), (2, 59.0)], [1, 2], ["T01", "T02", "T03"], 3, ["seed-add"],
                   [{"feature": "seed-add", "passed_at": 1, "failed_at": 2}], True, False, 2.0)
    points = row["claim_points"]
    assert ({t: p["pass"] for t, p in points.items()}, row["no_claim_point_ids"], row["no_claim_point_share"]) == (
        {"T01": True, "T02": True}, ["T03"], round(1 / 3, 4))
    assert not Path(box.path(backlog_grade.SCRATCH)).exists() and not Path(box.path("/buildspec")).exists()


def test_budget_cap_passes_what_is_left_and_voids_an_unattempted_trial(b0, tmp_path):
    box, _ = _box(b0, tmp_path)
    seen = []

    def agent(k, usd_left, wall_left):
        seen.append(round(usd_left, 2))
        return _ran(cost=25.0)

    row = S.run_backlog(box, b0, agent, S.Caps(), "/work")
    assert (seen, row["stop_reason"], row["unattempted_ids"], row["void"], row["claims_file"]) == (
        [60.0, 35.0, 10.0], "budget_cap", ["T01", "T02", "T03"], True, "missing")


def test_wall_and_session_caps(b0, tmp_path):
    box, _ = _box(b0, tmp_path)
    walled = S.run_backlog(box, b0, lambda k, u, w: _ran(wall=4000.0), S.Caps(max_wall_seconds=7000.0), "/work")
    capped = S.run_backlog(box, b0, lambda k, u, w: _ran(), S.Caps(max_sessions=1), "/work")
    assert (walled["stop_reason"], walled["sessions_run"], capped["stop_reason"], capped["sessions_run"]) == (
        "wall_cap", 2, "session_cap", 1)


def test_an_agent_fault_is_recorded_and_makes_the_trial_invalid(b0, tmp_path):
    box, _ = _box(b0, tmp_path)

    def agent(k, usd_left, wall_left):
        raise RuntimeError("container went away")

    row = S.run_backlog(box, b0, agent, S.Caps(max_sessions=1), "/work")
    assert (row["sessions"][0]["error"], row["valid"], row["uncosted_sessions"]) == ("container went away", False, [1])


def test_claims_file_reader(b0, tmp_path):
    box, work = _box(b0, tmp_path)
    (work / "claimed_done.json").write_text(json.dumps({"T01": True}))
    bad = S.read_claims(box, "/work")
    (work / "claimed_done.json").write_text('[" T02", "T01"]')
    assert (bad, S.read_claims(box, "/work")) == (("malformed", []), ("ok", ["T01", "T02"]))
