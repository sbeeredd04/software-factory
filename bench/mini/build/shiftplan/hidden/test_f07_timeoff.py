"""F7: time off."""
import pytest
from conftest import reason_of

pytestmark = pytest.mark.feature("F7")


def test_day_off_blocks_placement(team):
    team.add_shift("mon", "2026-03-02", "09:00", "17:00")
    team.set_unavailable("Bo", "2026-03-02")
    assert reason_of(lambda: team.assign("mon", "Bo")) == "unavailable"


def test_other_days_unaffected(team):
    team.add_shift("tue", "2026-03-03", "09:00", "17:00")
    team.set_unavailable("Bo", "2026-03-02")
    team.assign("tue", "Bo")
    assert team.assigned("tue") == ["Bo"]


def test_day_off_on_a_working_day_refused(team):
    team.add_shift("mon", "2026-03-02", "09:00", "17:00")
    team.assign("mon", "Bo")
    with pytest.raises(ValueError):
        team.set_unavailable("Bo", "2026-03-02")


def test_bad_input(team):
    with pytest.raises(KeyError):
        team.set_unavailable("Zed", "2026-03-02")
    with pytest.raises(ValueError):
        team.set_unavailable("Bo", "2026-02-30")
