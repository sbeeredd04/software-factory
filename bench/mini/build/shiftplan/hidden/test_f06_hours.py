"""F6: weekly hours."""
import pytest
from conftest import reason_of

pytestmark = pytest.mark.feature("F6")


@pytest.fixture
def capped(plan):
    plan.add_person("Dee", max_hours=16)
    plan.add_shift("fri", "2026-03-06", "09:00", "17:00")
    plan.add_shift("sat", "2026-03-07", "09:00", "17:00")
    plan.add_shift("sun", "2026-03-08", "09:00", "17:00")
    plan.add_shift("mon", "2026-03-09", "09:00", "17:00")
    return plan


def test_reaching_the_maximum_is_fine(capped):
    capped.assign("sat", "Dee")
    capped.assign("sun", "Dee")
    assert capped.schedule("Dee") == ["sat", "sun"]


def test_going_over_is_refused(capped):
    capped.assign("sat", "Dee")
    capped.assign("sun", "Dee")
    assert reason_of(lambda: capped.assign("fri", "Dee")) == "hours"


def test_weeks_start_on_monday(capped):
    capped.assign("sat", "Dee")
    capped.assign("sun", "Dee")
    capped.assign("mon", "Dee")
    assert capped.schedule("Dee") == ["sat", "sun", "mon"]


def test_taking_someone_off_frees_hours(capped):
    capped.assign("sat", "Dee")
    capped.assign("sun", "Dee")
    capped.unassign("sun", "Dee")
    capped.assign("fri", "Dee")
    assert capped.schedule("Dee") == ["fri", "sat"]


def test_fractional_hours(plan):
    plan.add_person("Eli", max_hours=7.5)
    plan.add_shift("a", "2026-03-02", "06:30", "14:00")
    plan.add_shift("b", "2026-03-03", "09:00", "09:30")
    plan.assign("a", "Eli")
    assert reason_of(lambda: plan.assign("b", "Eli")) == "hours"
