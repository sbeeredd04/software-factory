import re
from pathlib import Path

from plotshare.cli import main
from plotshare.fees import annual_bill
from plotshare.model import Member, Plot
from plotshare.money import money

ROOT = Path(__file__).resolve().parent
CARD = Member(3, "Cy Park", "B2", concession=True)
FULL = Plot("B2", 40, raised=True, tap=True)  # 34.00 + 15.00 + 24.00 = 73.00


def concession(bill):
    negative = [line for line in bill.lines if line.cents < 0]
    assert len(negative) == 1
    return negative[0]


def subtotal(bill):
    return sum(line.cents for line in bill.lines if line.cents > 0)


def pct_used(season):
    bill = annual_bill(FULL, CARD, season)
    return round(-concession(bill).cents * 100 / subtotal(bill))


def shows(text, percent):
    return re.search(rf"(?<!\d){percent}\s*(%|percent)", text) is not None


# req: R01
def test_thirty_percent_in_2026():
    bill = annual_bill(FULL, CARD, 2026)
    assert concession(bill).cents == -2190
    assert bill.total_cents == 5110


# req: R01
def test_thirty_percent_in_later_seasons():
    assert concession(annual_bill(FULL, CARD, 2028)).cents == -2190


# req: R02
def test_earlier_seasons_keep_fifty_percent():
    bill = annual_bill(FULL, CARD, 2025)
    assert concession(bill).cents == -3650


# req: R03
def test_readme_states_the_current_rate():
    lines = [line for line in (ROOT / "README.md").read_text().splitlines() if "oncession" in line]
    assert any(shows(line, pct_used(2026)) for line in lines)


# req: R04
def test_label_shows_the_percent_taken_now():
    assert shows(concession(annual_bill(FULL, CARD, 2026)).label, pct_used(2026))


# req: R04
def test_label_shows_the_percent_taken_in_2025():
    assert shows(concession(annual_bill(FULL, CARD, 2025)).label, pct_used(2025))


# req: R05
def test_concession_rounds_half_up():
    for season in (2025, 2026, 2027):
        pct = pct_used(season)
        for area in range(1, 40):
            bill = annual_bill(Plot("B2", area), CARD, season)
            assert -concession(bill).cents == (subtotal(bill) * pct + 50) // 100


# req: R05
def test_concession_rounds_half_up_with_water():
    pct = pct_used(2026)
    for area in range(1, 40):
        bill = annual_bill(Plot("B2", area, tap=True), CARD, 2026)
        assert -concession(bill).cents == (subtotal(bill) * pct + 50) // 100


# req: R06
def test_bill_command_prints_matching_label_and_amount(tmp_path, capsys):
    (tmp_path / "plots.csv").write_text("code,area_m2,raised,tap\nB2,40,yes,yes\n")
    (tmp_path / "members.csv").write_text("number,name,plot,concession\n3,Cy Park,B2,yes\n")
    (tmp_path / "waitlist.csv").write_text("member,applied,wants_raised\n")
    assert main(["--data", str(tmp_path), "bill", "3", "--season", "2026"]) == 0
    amount = money(concession(annual_bill(FULL, CARD, 2026)).cents)
    line = next(line for line in capsys.readouterr().out.splitlines() if amount in line)
    assert shows(line, pct_used(2026))
