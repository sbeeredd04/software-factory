"""Earlier features must behave exactly as before once later features are built."""
import pytest
from conftest import reason_of


@pytest.mark.feature("F3", "F4", "F5", "F6", "F7", "F10")
def test_plain_placement_still_works_with_every_rule(team):
    team.add_shift("s1", "2026-03-02", "09:00", "17:00", needed=2)
    team.assign("s1", "Bo")
    team.assign("s1", "Ana")
    assert team.assigned("s1") == ["Bo", "Ana"]
    assert reason_of(lambda: team.assign("s1", "Cy")) == "full"


@pytest.mark.feature("F3", "F4")
def test_full_reported_before_role(team):
    team.add_shift("till", "2026-03-02", "09:00", "17:00", role="till")
    team.assign("till", "Ana")
    assert reason_of(lambda: team.assign("till", "Bo")) == "full"


@pytest.mark.feature("F5", "F10")
def test_back_to_back_still_allowed_with_rest_rule(team):
    team.add_shift("a", "2026-03-02", "09:00", "13:00")
    team.add_shift("b", "2026-03-02", "13:00", "17:00")
    team.assign("a", "Bo")
    team.assign("b", "Bo")
    assert team.schedule("Bo") == ["a", "b"]


@pytest.mark.feature("F8", "F10", "F7", "F9")
def test_auto_fill_respects_rest(team):
    team.add_shift("mon-close", "2026-03-02", "14:00", "22:00")
    team.add_shift("tue-open", "2026-03-03", "06:00", "14:00", role="till")
    team.set_unavailable("Cy", "2026-03-03")
    assert team.auto_fill() == [("mon-close", "Ana")]
    assert team.gaps() == [{"shift_id": "tue-open", "needed": 1, "filled": 0, "missing": 1}]


@pytest.mark.feature("F8", "F6")
def test_auto_fill_respects_weekly_maximum(plan):
    plan.add_person("Dee", max_hours=8)
    for day in ("2026-03-02", "2026-03-03"):
        plan.add_shift(day, day, "09:00", "17:00")
    assert plan.auto_fill() == [("2026-03-02", "Dee")]


@pytest.mark.feature("F9", "F3")
def test_coverage_follows_unassign(team):
    team.add_shift("s1", "2026-03-02", "09:00", "17:00")
    team.assign("s1", "Ana")
    team.unassign("s1", "Ana")
    assert team.gaps() == [{"shift_id": "s1", "needed": 1, "filled": 0, "missing": 1}]


@pytest.mark.feature("F2", "F8")
def test_shift_details_unchanged_by_filling(team):
    team.add_shift("s1", "2026-03-02", "09:00", "17:30", needed=2)
    team.auto_fill()
    assert team.shift("s1") == {"id": "s1", "day": "2026-03-02", "start": "09:00", "end": "17:30",
                                "role": None, "needed": 2, "hours": 8.5}


@pytest.mark.feature("F1", "F7")
def test_person_details_unchanged_by_time_off(team):
    team.set_unavailable("Ana", "2026-03-02")
    assert team.person("Ana") == {"name": "Ana", "roles": ["till"], "max_hours": 40}
