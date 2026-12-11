from datetime import date

from hivelog.harvest import in_season, off_season, season_totals
from hivelog.models import Harvest
from hivelog.report import harvest_csv, harvest_report


# req: R01
def test_season_starts_march_15():
    assert in_season(date(2027, 3, 15))
    assert not in_season(date(2027, 3, 14))


# req: R01
def test_report_total_includes_late_march():
    items = [Harvest("A1", date(2027, 3, 20), 5.0), Harvest("A1", date(2027, 6, 1), 4.0)]
    assert "season total: 9.0 kg" in harvest_report(items, 2027)


# req: R02
def test_october_15_in_season():
    assert in_season(date(2027, 10, 15))


# req: R02
def test_october_16_off_season():
    assert not in_season(date(2027, 10, 16))


# req: R03
def test_early_march_listed_off_season():
    items = [Harvest("A1", date(2027, 3, 1), 1.0), Harvest("A1", date(2027, 6, 1), 2.0)]
    assert [h.day for h in off_season(items, 2027)] == [date(2027, 3, 1)]


# req: R03
def test_november_not_in_totals():
    items = [Harvest("A1", date(2027, 11, 2), 3.0), Harvest("A1", date(2027, 6, 1), 2.0)]
    assert season_totals(items, 2027) == {"A1": 2.0}


# req: R04
def test_totals_one_decimal():
    items = [Harvest("A1", date(2027, 6, 1), 4.04), Harvest("A1", date(2027, 7, 1), 4.03)]
    assert "8.1 kg" in harvest_report(items, 2027)


# req: R05
def test_other_years_left_out():
    items = [Harvest("A1", date(2026, 6, 1), 7.0), Harvest("A1", date(2027, 6, 1), 2.0)]
    assert season_totals(items, 2027) == {"A1": 2.0}


# req: R06
def test_midsummer_still_in_season():
    assert in_season(date(2027, 6, 1))


# req: R07
def test_harvest_csv_unchanged():
    items = [Harvest("B2", date(2027, 3, 20), 3.0), Harvest("A1", date(2027, 6, 1), 4.0)]
    assert harvest_csv(items) == "hive,date,kg\nB2,2027-03-20,3.0\nA1,2027-06-01,4.0\n"


# req: R08
def test_report_total_sums_every_hive():
    items = [Harvest("A1", date(2027, 5, 20), 5.0), Harvest("B2", date(2027, 6, 1), 4.0),
             Harvest("A1", date(2027, 8, 1), 1.5)]
    text = harvest_report(items, 2027)
    assert "season total: 10.5 kg" in text
    assert "6.5 kg" in text
