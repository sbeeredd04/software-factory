from datetime import datetime

from ferryfare.cli import main
from ferryfare.timetable import Departure, next_departure, parse_timetable


# req: R01
def test_rolls_over_after_last_sailing():
    dep = next_departure("HAV", datetime(2027, 3, 1, 23, 0))
    assert dep.depart == datetime(2027, 3, 2, 6, 40)


# req: R01
def test_rolls_over_just_after_last_sailing():
    dep = next_departure("HAV", datetime(2027, 3, 1, 22, 51))
    assert dep.depart == datetime(2027, 3, 2, 6, 40)
    assert dep.dest == "TAR"


# req: R02
def test_saturday_night_uses_sunday_service():
    dep = next_departure("HAV", datetime(2027, 3, 6, 23, 0))
    assert dep.depart == datetime(2027, 3, 7, 10, 0)


# req: R03
def test_closed_date_skipped():
    dep = next_departure("HAV", datetime(2027, 12, 24, 23, 0))
    assert dep.depart == datetime(2027, 12, 26, 10, 0)


# req: R04
def test_sunday_only_port_found_from_monday():
    dep = next_departure("BRI", datetime(2027, 3, 1, 8, 0))
    assert dep.depart == datetime(2027, 3, 7, 12, 0)


# req: R04
def test_port_without_sailings_gives_none():
    assert next_departure("OSP", datetime(2027, 3, 1, 8, 0)) is None


# req: R11
def test_search_stops_after_seven_days():
    # Saturday-only sailing; 25 Dec 2027 and 1 Jan 2028 are closed Saturdays,
    # so the next one runs 14 days after the start.
    sailings = parse_timetable("sat BRI 12:00 HAV 13:30")
    assert next_departure("BRI", datetime(2027, 12, 25, 8, 0), sailings) is None


# req: R05
def test_overnight_arrives_next_day():
    dep = next_departure("HAV", datetime(2027, 3, 1, 22, 0))
    assert dep.depart == datetime(2027, 3, 1, 22, 50)
    assert dep.arrive == datetime(2027, 3, 2, 0, 35)


# req: R06
def test_exact_time_same_day_kept():
    dep = next_departure("TAR", datetime(2027, 3, 1, 7, 40))
    assert dep.depart == datetime(2027, 3, 1, 7, 40)


# req: R07
def test_cli_shows_date_when_not_today(capsys):
    assert main(["next", "HAV", "--at", "2027-03-01T23:00"]) == 0
    out = capsys.readouterr().out
    assert "Tue 02 Mar 06:40" in out


# req: R08
def test_result_is_a_departure():
    dep = next_departure("TAR", datetime(2027, 3, 1, 20, 0))
    assert isinstance(dep, Departure)
    assert (dep.origin, dep.dest) == ("TAR", "HAV")
    assert dep.depart == datetime(2027, 3, 2, 7, 40)
