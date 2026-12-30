"""Public, invented inputs for the paper's recount. No saved lab data is required."""

import runpy

import pytest

from conftest import REPO

recount = runpy.run_path(str(REPO / "docs" / "paper" / "check_changes.py"))


def delivery(before, after, touched):
    return dict(r1_failed=before, r2_failed=after, r1=not before, r2=not after,
                wrong_at_the_read=["correction"] if touched else [], reworked=touched)


def test_repair_can_hide_a_regression_with_no_change_in_task_score():
    rows = [delivery(["a", "b"], ["c"], True), delivery(["a"], ["a"], False),
            delivery([], [], True), delivery(["a"], [], True)]
    data = recount["count"](rows, "example")
    assert data["deliveries"] == {"total": 4, "passed_before": 1, "passed_after": 2}
    runs = data["reworks"]
    assert (runs["total"], runs["full_fix"], runs["partial_fix"], runs["kept_pass"], runs["swaps"]) == (3, 1, 1, 1, 1)
    assert data["checks_in_reworks"] == dict(failed_before=3, cleared=3, new=1, failed_after=1,
                                             excluded_before=0, excluded_after=0)


def test_same_starting_checks_and_exclusions_for_both_replays():
    broken = "test_readme_states_the_limit"
    row = dict(failed_before=["a", broken], pass_before=False, strikes=[[1, "rule"]],
               read={"failed": [broken], "pass": True}, again={"failed": ["a", broken], "pass": False})
    read, again = [recount["count"]([row], "H51", arm)["checks_in_reworks"] for arm in ("read", "again")]
    assert read["failed_before"] == again["failed_before"] == read["excluded_before"] == 1
    assert read["cleared"] == 1 and again["cleared"] == 0
    del row["again"]
    with pytest.raises(ValueError, match="unpaired"):
        recount["count"]([row], "H51", "read")


def test_recount_refuses_missing_verdict_and_unexplained_change():
    row = delivery([], [], False)
    del row["r2"]
    with pytest.raises(ValueError, match="inconsistent r2"):
        recount["count"]([row], "example")
    with pytest.raises(ValueError, match="changed without rework"):
        recount["count"]([delivery(["x"], ["y"], False)], "example")
