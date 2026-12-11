"""F9: coverage report."""
import pytest

pytestmark = pytest.mark.feature("F9")


@pytest.fixture
def rota(team):
    team.add_shift("tue", "2026-03-03", "09:00", "17:00")
    team.add_shift("mon", "2026-03-02", "09:00", "17:00", needed=2)
    team.assign("mon", "Ana")
    team.assign("tue", "Bo")
    return team


def test_coverage_in_shift_order(rota):
    assert rota.coverage() == [
        {"shift_id": "mon", "needed": 2, "filled": 1, "missing": 1},
        {"shift_id": "tue", "needed": 1, "filled": 1, "missing": 0},
    ]


def test_gaps_lists_only_short_shifts(rota):
    assert rota.gaps() == [{"shift_id": "mon", "needed": 2, "filled": 1, "missing": 1}]


def test_empty_rota(plan):
    assert plan.coverage() == []
    assert plan.gaps() == []
