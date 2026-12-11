from datetime import datetime, timedelta

import pytest

from kilnlog.cones import cone_temp, is_high_fire
from kilnlog.firings import schedule, standard_firing
from kilnlog.program import Segment, duration_minutes, peak_c

START = datetime(2026, 6, 8, 8, 0)


def test_heating_segments():
    assert duration_minutes([Segment(100, 620), Segment(50, 670, hold=20)]) == 360 + 60 + 20


def test_bad_segments():
    with pytest.raises(ValueError):
        Segment(0, 600)
    with pytest.raises(ValueError):
        duration_minutes([])


def test_cones():
    assert cone_temp("04") == 1060
    assert is_high_fire("10") and not is_high_fire("6")
    with pytest.raises(ValueError):
        cone_temp("11")


def test_bisque_end_time():
    firing = standard_firing("B1", "big", "bisque", "04", START)
    assert peak_c(firing.segments) == 1060
    assert firing.end == START + timedelta(minutes=435 + 184 + 10)


def test_overlap_on_the_same_kiln_is_rejected():
    first = standard_firing("B1", "big", "bisque", "04", START)
    with pytest.raises(ValueError):
        schedule([first], standard_firing("B2", "big", "bisque", "04", START + timedelta(hours=2)))


def test_other_kiln_is_independent():
    first = standard_firing("B1", "big", "bisque", "04", START)
    second = standard_firing("B2", "small", "bisque", "04", START + timedelta(hours=2))
    assert [f.id for f in schedule([first], second)] == ["B1", "B2"]
