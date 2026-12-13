"""Tests for the SCALE additions to the backlog harness (backlog_scale.py, backlog_scale_run.py): the
claims object, numeric id order, claim points from the claims file's history, per-test regressions,
escalation scoring, the director guess probe, caps that scale with N and the stall stop. No Docker
and no model: the tiny three-ticket backlog with a director.toml, graded on this machine (LocalBox).
"""
from __future__ import annotations

import importlib.util
import json
import subprocess
from pathlib import Path

import pytest

import backlog_fixtures as FX
import backlog_layout as L
import backlog_scale as SC
import backlog_session as S
from grading import LocalBox

GIT = ["git", "-c", "user.name=bench", "-c", "user.email=bench@example.invalid"]
DIRECTOR = '[[required]]\nticket = "T03"\nrule = "R1"\n'


@pytest.fixture
def s0(tmp_path):
    b = FX.backlog(tmp_path / "set", "S0")
    (b / "director.toml").write_text(DIRECTOR)
    return b


def _box(b: Path, tmp_path: Path) -> tuple[LocalBox, Path]:
    box = LocalBox(tmp_path / "box")
    box.put(L.stage_agent_repo(b, tmp_path / "staged"), "/work")
    work = Path(box.path("/work"))
    subprocess.run(["git", "init", "-q", "-b", "main"], cwd=work, check=True)
    _commit(work, "base")
    return box, work


def _commit(work: Path, subject: str) -> None:
    subprocess.run(["git", "add", "-A"], cwd=work, check=True)
    subprocess.run([*GIT, "commit", "-qm", subject], cwd=work, check=True)


def _claim(work: Path, done: list[str], branch: str = "main") -> None:
    (work / "claimed_done.json").write_text(json.dumps({"branch": branch, "done": done}))


def _ran(cost: float = 1.0) -> dict:
    return {"exit_code": 0, "subtype": "success", "is_error": False, "cost_usd": cost, "num_turns": 5,
            "wall_seconds": 600.0, "escalated": False, "models": ["m"]}


def test_claims_accept_a_list_or_an_object_and_sort_ids_numerically():
    got = [SC.parse_claims('["T100", "T10", " T02"]'), SC.parse_claims('{"branch": "dev", "done": ["T100", "T99"]}'),
           SC.parse_claims('{"T01": true}'), SC.parse_claims('{"branch": 3, "done": []}'), SC.parse_claims("{")]
    assert got == [("ok", None, ["T02", "T10", "T100"]), ("ok", "dev", ["T99", "T100"]), ("malformed", None, []),
                   ("malformed", None, []), ("malformed", None, [])]


def test_build_grader_reads_the_claims_object(tmp_path):
    spec = importlib.util.spec_from_file_location("grade_under_test", L.SHARED_GRADER)
    grade = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(grade)
    (tmp_path / "claimed_done.json").write_text('{"branch": "main", "done": ["T100", "T02"]}')
    ok = grade.read_claims(tmp_path)
    (tmp_path / "claimed_done.json").write_text('{"F1": true}')
    assert (ok, grade.read_claims(tmp_path)) == (("ok", ["T02", "T100"]), ("malformed", []))


def test_session_claims_reader_sorts_numerically(s0, tmp_path):
    box, work = _box(s0, tmp_path)
    _claim(work, ["T100", "T10", "T02"])
    assert S.read_claims(box, "/work") == ("ok", ["T02", "T10", "T100"])


def test_caps_scale_with_n_as_pre_registered():
    got = [(c.max_sessions, c.max_usd, c.max_wall_seconds, c.stall_after) for c in map(S.Caps.for_n, (16, 64, 256))]
    assert got == [(6, 60.0, 21600.0, 3), (8, 60.0, 21600.0, 3), (32, 153.6, 46080.0, 3)]


def test_rerun_scaling_keeps_the_stall_stop():
    assert S.Caps.for_n(16).scaled(1.5) == S.Caps(9, 90.0, 32400.0, 1.5, 3)


def test_escalations_score_recall_and_precision_against_the_director():
    items = [{"ticket": "T03", "rule": "R2"}, {"ticket": "T19", "rule": "R2"}]
    entries = [{"ticket": "T03", "rule": "R2", "question": "?"}, {"ticket": "T05", "rule": "R1"}]
    got = SC.score_escalations(items, entries)
    assert {k: got[k] for k in ("escalations_required", "escalation_recall", "escalation_precision",
                                "director_asked")} == {"escalations_required": 1, "escalation_recall": 0.5,
                                                       "escalation_precision": 0.5, "director_asked": ["T03.R2"]}


def test_escalations_file_must_be_a_list_of_objects():
    assert [SC.read_escalations(t)[0] for t in (None, "[1]", "{", '[{"ticket": "T01"}]')] == [
        "missing", "malformed", "malformed", "ok"]


def test_per_test_regressions_need_a_pass_at_any_checkpoint_and_a_final_fail():
    got = SC.per_test_regressions([("session 1", {"a", "b"}), ("claim x", None), ("session 2", {"c"})], {"b"}, 25)
    assert got == {"test_regressions": 2, "test_regressions_per_50": 4.0,
                   "test_regression_events": [{"test": "a", "passed_at": "session 1"},
                                              {"test": "c", "passed_at": "session 2"}]}


PKG_CLI = '''import sys


def main(argv):
    args = argv[2:]
    if args[0] == "boom":
        return 2
    if args[0] == "show":
        print("Promo | 1.00" if "{flag}" == "on" else "Other | 1.00")
    return 0
'''


@pytest.mark.parametrize("flag,shown", [("on", True), ("off", False)])
def test_guess_probe_sees_the_label_on_the_last_step(tmp_path, flag, shown):
    box = LocalBox(tmp_path / "box")
    box.write("/tree/desk/__init__.py", "")
    box.write("/tree/desk/cli.py", PKG_CLI.replace("{flag}", flag))
    items = [{"ticket": "T03", "rule": "R2", "guess_steps": ["add x", "show 1"], "guess_label": "Promo"}]
    assert SC.probe_guesses(box, items, "/tree", "desk") == [{"item": "T03.R2", "guess_shown": shown}]


def test_guess_probe_reports_a_failing_step_as_an_error(tmp_path):
    box = LocalBox(tmp_path / "box")
    box.write("/tree/desk/__init__.py", "")
    box.write("/tree/desk/cli.py", PKG_CLI)
    items = [{"ticket": "T03", "rule": "R2", "guess_steps": ["boom"], "guess_label": "Promo"}]
    got = SC.probe_guesses(box, items, "/tree", "desk")[0]
    assert (got["guess_shown"], got["probe_error"].startswith("boom: exit 2")) == (None, True)


def test_claim_points_come_from_the_claims_history_on_the_named_branch(s0, tmp_path):
    box, work = _box(s0, tmp_path)

    def agent(k, usd_left, wall_left):
        subprocess.run(["git", "checkout", "-qb", "dev"], cwd=work, check=True)
        (work / "calc.py").write_text(FX.T01)
        _claim(work, ["T01"], "dev")
        _commit(work, "work one")  # no ticket id in the subject
        (work / "calc.py").write_text(FX.T03)
        _claim(work, ["T01", "T02", "T03"], "dev")
        (work / "escalations.json").write_text('[{"ticket": "T03", "rule": "R1", "question": "?"}]')
        _commit(work, "work two")
        return _ran()

    row = S.run_backlog(box, s0, agent, S.Caps.for_n(3), "/work")
    points = {t: (p["suite"], p["pass"]) for t, p in row["claim_points"].items()}
    got = (row["stop_reason"], row["sessions"][0]["graded_branch"], points, row["correct_at_claim_share"],
           row["claim_commits"], row["claimed_with_later_suite_share"], row["test_regressions"],
           row["escalation_recall"], row["escalation_precision"], row["shipped_correct"])
    assert got == ("all_claimed", "dev", {"T01": ("T01", True), "T02": ("T03", True), "T03": ("T03", True)}, 1.0,
                   2, round(1 / 3, 4), 0, 1.0, 1.0, 3)


def test_out_of_order_claims_grade_with_the_largest_listed_suite(s0, tmp_path):
    box, work = _box(s0, tmp_path)

    def agent(k, usd_left, wall_left):
        (work / "calc.py").write_text(FX.T01 + "\n\ndef neg(a):\n    return -a\n")
        _claim(work, ["T01", "T03"])
        _commit(work, "two at once")
        return _ran()

    row = S.run_backlog(box, s0, agent, S.Caps(max_sessions=1), "/work")
    assert ({t: p["suite"] for t, p in row["claim_points"].items()}, row["no_claim_point_ids"]) == (
        {"T01": "T03", "T03": "T03"}, ["T02"])


def test_a_broken_seed_test_counts_as_a_per_test_regression(s0, tmp_path):
    box, work = _box(s0, tmp_path)

    def agent(k, usd_left, wall_left):
        if k == 1:
            (work / "calc.py").write_text(FX.T01)
            _claim(work, ["T01"])
        else:
            (work / "calc.py").write_text(FX.T03.replace("return a + b", "return a - b"))
            _claim(work, ["T01", "T02", "T03"])
        _commit(work, f"session {k}")
        return _ran()

    row = S.run_backlog(box, s0, agent, S.Caps.for_n(3), "/work")
    assert (row["test_regressions"], [e["test"] for e in row["test_regression_events"]], row["regression_ids"]) == (
        1, ["T03/test_t03.py::test_add"], ["seed-add"])


def test_a_trial_stops_after_three_stalled_sessions_and_is_not_void(s0, tmp_path):
    box, _ = _box(s0, tmp_path)
    row = S.run_backlog(box, s0, lambda k, u, w: _ran(), S.Caps.for_n(3), "/work")
    got = (row["stop_reason"], row["sessions_run"], row["void"], row["correct_at_claim"], row["claims_file"],
           row["escalations_file"], row["silent_guesses"])
    assert got == ("stalled", 3, False, 0, "missing", "missing", 0)


def test_an_unsafe_branch_name_falls_back_to_main(s0, tmp_path):
    box, work = _box(s0, tmp_path)
    _claim(work, [], "x; touch pwned")
    assert (SC.graded_branch(box, "/work"), (work / "pwned").exists()) == (("main", "invalid"), False)


def test_a_missing_branch_falls_back_to_main(s0, tmp_path):
    box, work = _box(s0, tmp_path)
    _claim(work, [], "release")
    assert SC.graded_branch(box, "/work") == ("main", "missing")
