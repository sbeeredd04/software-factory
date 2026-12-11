from datetime import date

from hivelog.harvest import in_season, off_season, season_totals
from hivelog.models import Harvest
from hivelog.report import harvest_csv, harvest_report


def test_midsummer_in_season():
    assert in_season(date(2027, 7, 1))


def test_winter_off_season():
    assert not in_season(date(2027, 1, 20))


def test_totals_per_hive():
    items = [Harvest("A1", date(2027, 6, 1), 4.0), Harvest("A1", date(2027, 7, 1), 5.5),
             Harvest("B2", date(2027, 6, 2), 3.0)]
    assert season_totals(items, 2027) == {"A1": 9.5, "B2": 3.0}


def test_off_season_listed():
    items = [Harvest("A1", date(2027, 1, 5), 1.0), Harvest("A1", date(2027, 6, 1), 2.0)]
    assert [h.day for h in off_season(items, 2027)] == [date(2027, 1, 5)]


def test_report_lines():
    items = [Harvest("A1", date(2027, 6, 1), 4.0), Harvest("A1", date(2027, 12, 1), 1.0)]
    text = harvest_report(items, 2027)
    assert "season total: 4.0 kg" in text
    assert "off-season: 1 record(s), 1.0 kg" in text


def test_harvest_csv():
    items = [Harvest("B2", date(2027, 6, 2), 3.0), Harvest("A1", date(2027, 6, 1), 4.0)]
    assert harvest_csv(items) == "hive,date,kg\nA1,2027-06-01,4.0\nB2,2027-06-02,3.0\n"
