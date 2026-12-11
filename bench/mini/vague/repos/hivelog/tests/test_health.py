from datetime import date

import pytest

from hivelog.health import grade, latest_by_hive, score
from hivelog.models import Inspection


def make(**changes):
    values = dict(hive="A1", day=date(2027, 5, 1), frames_brood=8, queen_seen=True)
    values.update(changes)
    return Inspection(**values)


def test_clean_hive_scores_full():
    assert score(make()) == 100


def test_penalties_add_up():
    assert score(make(queen_seen=False, frames_brood=2, queen_cells=1, temper="nervous")) == 50


def test_mites_lower_the_score():
    assert score(make(mites=20)) < score(make())


def test_grades():
    assert [grade(p) for p in (100, 80, 79, 50, 49)] == ["good", "good", "watch", "watch", "poor"]


def test_latest_by_hive():
    older, newer = make(day=date(2027, 5, 1)), make(day=date(2027, 6, 1))
    assert latest_by_hive([newer, older])["A1"] is newer


def test_bad_sample_rejected():
    with pytest.raises(ValueError):
        make(sample_bees=0)
