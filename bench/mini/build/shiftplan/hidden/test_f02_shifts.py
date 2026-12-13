"""F2: shifts."""
import pytest

pytestmark = pytest.mark.feature("F2")


def test_shift_lookup_with_hours(plan):
    plan.add_shift("mon-am", "2026-03-02", "09:00", "17:00")
    assert plan.shift("mon-am") == {"id": "mon-am", "day": "2026-03-02", "start": "09:00", "end": "17:00",
                                    "role": None, "needed": 1, "hours": 8.0}


def test_half_hours_and_role(plan):
    plan.add_shift("s1", "2026-03-02", "06:30", "14:00", role="till", needed=2)
    found = plan.shift("s1")
    assert (found["hours"], found["role"], found["needed"]) == (7.5, "till", 2)


def test_shifts_in_time_order(plan):
    plan.add_shift("b", "2026-03-03", "09:00", "12:00")
    plan.add_shift("c", "2026-03-02", "13:00", "15:00")
    plan.add_shift("a", "2026-03-02", "13:00", "14:00")
    plan.add_shift("d", "2026-03-02", "08:00", "10:00")
    assert plan.shifts() == ["d", "a", "c", "b"]


@pytest.mark.parametrize("day,start,end", [
    ("2026-03-02", "09:00", "09:00"),
    ("2026-03-02", "17:00", "09:00"),
    ("2026-03-02", "24:00", "23:00"),
    ("2026-03-02", "9:00", "17:00"),
    ("2026-02-30", "09:00", "17:00"),
    ("next monday", "09:00", "17:00"),
])
def test_bad_times_refused(plan, day, start, end):
    with pytest.raises(ValueError):
        plan.add_shift("s1", day, start, end)
    assert plan.shifts() == []


def test_bad_needed_refused(plan):
    with pytest.raises(ValueError):
        plan.add_shift("s1", "2026-03-02", "09:00", "17:00", needed=0)


def test_duplicate_id_refused(plan):
    plan.add_shift("s1", "2026-03-02", "09:00", "17:00")
    with pytest.raises(ValueError):
        plan.add_shift("s1", "2026-03-03", "09:00", "17:00")


def test_unknown_shift(plan):
    with pytest.raises(KeyError):
        plan.shift("nope")
