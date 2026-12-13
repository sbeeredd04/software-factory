"""T16 KPI summary."""
import pytest


@pytest.mark.feature("T16")
def test_kpis_on_a_fresh_desk(desk):
    # rule: T16.R1
    assert desk.ok("kpis --on 2026-01-02") == ["units | 4", "occupied | 0", "out of service | 0", "held | 0",
                                               "occupancy | 0%", "autopay | 0", "notices | 0", "overdue | 0.00"]


@pytest.mark.feature("T16")
def test_kpis(desk):
    # rule: T16.R2
    # rule: T16.R3
    # rule: T16.R4
    desk.ok("move-in A101 ann --on 2026-01-05")
    desk.ok("out-of-service C301 'paint' --on 2026-01-05")
    desk.ok("hold A102 bob --on 2026-01-09")
    desk.ok("autopay cy --card 4242 --on 2026-01-05")
    desk.ok("give-notice 1 --on 2026-01-06")
    assert desk.ok("kpis --on 2026-01-10") == ["units | 4", "occupied | 1", "out of service | 1", "held | 1",
                                               "occupancy | 33%", "autopay | 1", "notices | 1", "overdue | 59.19"]


@pytest.mark.feature("T16")
def test_kpis_counts_after_the_day(desk):
    # rule: T16.R2
    # rule: T16.R4
    desk.ok("move-in A101 ann --on 2026-01-05")
    desk.ok("hold A102 bob --on 2026-01-09")
    desk.ok("give-notice 1 --on 2026-01-05")
    lines = desk.ok("kpis --on 2026-02-05")
    assert lines[3] == "held | 0"
    assert lines[6] == "notices | 0"
    assert lines[7] == "overdue | 59.19"


@pytest.mark.feature("T16")
def test_kpis_occupancy_rounds_down(desk):
    # rule: T16.R3
    desk.ok("move-in A101 ann --on 2026-01-05")
    desk.ok("move-in A102 bob --on 2026-01-05")
    assert desk.ok("kpis --on 2026-01-05")[4] == "occupancy | 50%"
    desk.ok("out-of-service C301 'paint' --on 2026-01-05")
    assert desk.ok("kpis --on 2026-01-05")[4] == "occupancy | 66%"


@pytest.mark.feature("T16")
def test_kpis_on_fixture(fixture):
    # rule: T16.R2
    # rule: T16.R4
    lines = fixture.ok("kpis --on 2026-03-10")
    assert lines[:4] == ["units | 53", "occupied | 35", "out of service | 0", "held | 0"]
    assert lines[4] == "occupancy | 66%"
    assert lines[5:7] == ["autopay | 0", "notices | 0"]
