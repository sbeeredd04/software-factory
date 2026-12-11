"""F8: fill the rota automatically."""
import pytest

pytestmark = pytest.mark.feature("F8")


@pytest.fixture
def week(team):
    team.add_shift("mon-am", "2026-03-02", "09:00", "13:00", needed=2)
    team.add_shift("mon-pm", "2026-03-02", "14:00", "18:00", role="till")
    team.add_shift("tue", "2026-03-03", "09:00", "17:00")
    return team


def test_fewest_hours_then_name(week):
    assert week.auto_fill() == [("mon-am", "Ana"), ("mon-am", "Bo"), ("mon-pm", "Cy"), ("tue", "Ana")]
    assert week.assigned("mon-am") == ["Ana", "Bo"]


def test_existing_placements_count(week):
    week.assign("mon-am", "Cy")
    assert week.auto_fill() == [("mon-am", "Ana"), ("mon-pm", "Ana"), ("tue", "Bo")]


def test_unfillable_places_stay_open(week):
    week.add_shift("lift", "2026-03-04", "09:00", "17:00", role="forklift", needed=2)
    made = week.auto_fill()
    assert [m for m in made if m[0] == "lift"] == [("lift", "Cy")]
    assert week.assigned("lift") == ["Cy"]


def test_rules_respected(team):
    team.add_shift("a", "2026-03-02", "09:00", "17:00", needed=3)
    team.set_unavailable("Ana", "2026-03-02")
    assert team.auto_fill() == [("a", "Bo"), ("a", "Cy")]


def test_second_run_does_nothing(week):
    week.auto_fill()
    assert week.auto_fill() == []
