from datetime import date

import pytest

from hivelog.health import grade, score
from hivelog.models import Inspection
from hivelog.store import parse_lines


def make(**changes):
    values = dict(hive="A1", day=date(2027, 5, 1), frames_brood=8, queen_seen=True)
    values.update(changes)
    return Inspection(**values)


# req: R01
def test_same_rate_same_score_double_sample():
    assert score(make(mites=6, sample_bees=300)) == score(make(mites=12, sample_bees=600))


# req: R01
def test_same_rate_same_score_small_sample():
    assert score(make(mites=4, sample_bees=200)) == score(make(mites=6, sample_bees=300))


# req: R02
def test_low_rate_no_penalty():
    assert score(make(mites=2, sample_bees=300)) == 100


# req: R02
def test_middle_band_costs_ten():
    assert score(make(mites=6, sample_bees=300)) == 90


# req: R02
def test_high_band_costs_twenty_five():
    assert score(make(mites=15, sample_bees=300)) == 75


# req: R03
def test_band_edges_are_middle():
    assert score(make(mites=3, sample_bees=300)) == 90
    assert score(make(mites=9, sample_bees=300)) == 90


# req: R04
def test_old_line_uses_300_sample():
    line = ('{"type": "inspection", "hive": "A1", "date": "2027-05-01", '
            '"frames_brood": 8, "queen_seen": true, "mites": 6}')
    loaded = parse_lines([line]).inspections[0]
    assert score(loaded) == score(make(mites=6, sample_bees=300))


# req: R05
def test_zero_sample_rejected():
    with pytest.raises(ValueError):
        make(sample_bees=0)


# req: R06
def test_other_penalties_unchanged():
    assert score(make(queen_seen=False, frames_brood=2, queen_cells=1, temper="nervous")) == 50


# req: R06
def test_defensive_temper_unchanged():
    assert score(make(temper="defensive")) == 90


# req: R07
def test_score_range_and_grade():
    worst = make(queen_seen=False, frames_brood=0, queen_cells=3, temper="defensive",
                 mites=90, sample_bees=300)
    assert 0 <= score(worst) <= 100
    assert grade(score(make(mites=1, sample_bees=300))) == "good"
