from datetime import datetime, timedelta

import pytest

from kilnlog.cli import main
from kilnlog.firings import schedule, standard_firing
from kilnlog.program import Segment, duration_minutes

START = datetime(2026, 6, 10, 8, 0)


def glaze(firing_id, kiln, start):
    return standard_firing(firing_id, kiln, "glaze", "6", start)


FIRST = glaze("G1", "big", START)
TRUE_END = START + timedelta(minutes=764)  # 290 + 174 + 100 + 15 + 184.8, rounded up


# req: R01
def test_cooling_segment_takes_positive_time():
    assert duration_minutes([Segment(100, 620), Segment(100, 420)]) == 360 + 120


# req: R01
def test_glaze_cone_six_ends_at_20_44():
    assert FIRST.end == TRUE_END


# req: R02
def test_hold_after_a_cooling_segment_counts():
    assert duration_minutes([Segment(100, 620), Segment(100, 420, hold=30)]) == 360 + 120 + 30


# req: R03
def test_schedule_command_prints_the_true_end(tmp_path, capsys):
    (tmp_path / "firings.csv").write_text("id,kiln,kind,cone,start\nG1,big,glaze,6,2026-06-10T08:00\n")
    assert main(["--data", str(tmp_path), "schedule"]) == 0
    assert "2026-06-10 20:44" in capsys.readouterr().out


# req: R04
def test_next_firing_twelve_hours_after_the_end_is_allowed():
    later = glaze("G2", "big", TRUE_END + timedelta(hours=12))
    assert [f.id for f in schedule([FIRST], later)] == ["G1", "G2"]


# req: R04
def test_next_firing_inside_twelve_hours_is_rejected():
    with pytest.raises(ValueError):
        schedule([FIRST], glaze("G2", "big", TRUE_END + timedelta(hours=11, minutes=59)))


# req: R05
def test_cooling_gap_is_per_kiln():
    other = glaze("G2", "small", TRUE_END + timedelta(minutes=1))
    assert len(schedule([FIRST], other)) == 2
    with pytest.raises(ValueError):
        schedule([FIRST], glaze("G3", "big", TRUE_END + timedelta(minutes=1)))


# req: R06
def test_start_during_the_controlled_cool_is_rejected():
    with pytest.raises(ValueError):
        schedule([FIRST], glaze("G2", "big", START + timedelta(hours=10)))


# req: R07
def test_gap_also_applies_before_an_existing_firing():
    later = glaze("G9", "big", START + timedelta(days=3))
    run = TRUE_END - START
    with pytest.raises(ValueError):
        schedule([later], glaze("G2", "big", later.start - run - timedelta(hours=2)))
    fine = glaze("G3", "big", later.start - run - timedelta(hours=12))
    assert len(schedule([later], fine)) == 2
