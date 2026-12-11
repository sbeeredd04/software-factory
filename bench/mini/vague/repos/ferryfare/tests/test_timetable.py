from datetime import date, datetime, time

from ferryfare.timetable import next_departure, parse_days, parse_timetable, sailings_on


def test_parse_days():
    assert parse_days("mon-sat") == frozenset(range(6))
    assert parse_days("sun") == frozenset({6})
    assert parse_days("daily") == frozenset(range(7))
    assert parse_days("mon,wed") == frozenset({0, 2})


def test_parse_timetable_skips_comments():
    rows = parse_timetable("# header\nmon HAV 06:00 GUL 06:30\n\n")
    assert len(rows) == 1
    assert rows[0].depart == time(6, 0)


def test_next_same_day():
    dep = next_departure("HAV", datetime(2027, 3, 1, 8, 0))
    assert dep.dest == "GUL"
    assert dep.depart == datetime(2027, 3, 1, 9, 10)


def test_sailing_at_exact_time_counts():
    dep = next_departure("TAR", datetime(2027, 3, 1, 7, 40))
    assert dep.depart == datetime(2027, 3, 1, 7, 40)


def test_sunday_service():
    dep = next_departure("HAV", datetime(2027, 3, 7, 8, 0))
    assert dep.depart == datetime(2027, 3, 7, 10, 0)


def test_closed_date_has_no_sailings():
    rows = parse_timetable("daily HAV 06:00 GUL 06:30")
    assert sailings_on(rows, "HAV", date(2027, 12, 25)) == []
