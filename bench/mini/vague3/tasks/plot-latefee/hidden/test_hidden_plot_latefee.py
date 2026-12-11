from datetime import date

from plotshare.cli import main
from plotshare.fees import annual_bill, due_date
from plotshare.model import Member, Plot
from plotshare.money import money, percent_of

PLAIN = Plot("B2", 30, tap=True)  # 25.50 rent + 24.00 water = 49.50
ANN = Member(7, "Ann Lee", "B2")
CARD = Member(8, "Bo Chan", "B2", concession=True)
EARLY = date(2026, 2, 1)
VERY_LATE = date(2026, 12, 1)


def fee_of(plot, member, season, paid):
    on_time = annual_bill(plot, member, season, paid_on=due_date(season))
    late = annual_bill(plot, member, season, paid_on=paid)
    return late.total_cents - on_time.total_cents


def late_pct():
    on_time = annual_bill(PLAIN, ANN, 2026, paid_on=EARLY)
    return round(fee_of(PLAIN, ANN, 2026, VERY_LATE) * 100 / on_time.total_cents)


def write_data(folder):
    (folder / "plots.csv").write_text("code,area_m2,raised,tap\nB2,30,no,yes\n")
    (folder / "members.csv").write_text("number,name,plot,concession\n7,Ann Lee,B2,no\n")
    (folder / "waitlist.csv").write_text("member,applied,wants_raised\n")


# req: R01
def test_day_thirty_is_not_late():
    assert annual_bill(PLAIN, ANN, 2026, paid_on=date(2026, 3, 31)).total_cents == 4950


# req: R01
def test_day_thirty_one_is_late():
    assert annual_bill(PLAIN, ANN, 2026, paid_on=date(2026, 4, 1)).total_cents > 4950


# req: R02
def test_fee_is_ten_percent_on_one_extra_line():
    on_time = annual_bill(PLAIN, ANN, 2026, paid_on=EARLY)
    late = annual_bill(PLAIN, ANN, 2026, paid_on=VERY_LATE)
    added = [line for line in late.lines if line not in on_time.lines]
    assert len(late.lines) == len(on_time.lines) + 1
    assert [line.cents for line in added] == [495]
    assert late.total_cents == 5445


# req: R03
def test_concession_members_pay_it_on_what_they_owe():
    on_time = annual_bill(PLAIN, CARD, 2026, paid_on=EARLY)
    fee = fee_of(PLAIN, CARD, 2026, VERY_LATE)
    assert fee > 0
    assert fee == percent_of(on_time.total_cents, late_pct())


# req: R04
def test_nothing_due_before_the_first_of_march():
    assert fee_of(PLAIN, ANN, 2026, date(2026, 2, 27)) == 0
    assert fee_of(PLAIN, ANN, 2026, VERY_LATE) > 0


# req: R04
def test_due_date_follows_the_bill_season():
    assert fee_of(PLAIN, ANN, 2025, date(2026, 2, 20)) > 0
    assert fee_of(PLAIN, ANN, 2027, date(2027, 2, 20)) == 0


# req: R05
def test_fee_rounds_half_up():
    pct = late_pct()
    assert pct > 0
    for area in range(21, 60):
        plot = Plot("B2", area)
        owed = annual_bill(plot, ANN, 2026, paid_on=EARLY).total_cents
        assert fee_of(plot, ANN, 2026, VERY_LATE) == (owed * pct + 50) // 100


# req: R06
def test_bill_command_shows_the_fee(tmp_path, capsys):
    write_data(tmp_path)
    fee = fee_of(PLAIN, ANN, 2026, VERY_LATE)
    assert fee > 0
    assert main(["--data", str(tmp_path), "bill", "7", "--season", "2026", "--paid", "01/12/2026"]) == 0
    assert money(fee) in capsys.readouterr().out


# req: R06
def test_bill_command_shows_the_new_total(tmp_path, capsys):
    write_data(tmp_path)
    late = annual_bill(PLAIN, ANN, 2026, paid_on=VERY_LATE)
    assert main(["--data", str(tmp_path), "bill", "7", "--season", "2026", "--paid", "01/12/2026"]) == 0
    out = capsys.readouterr().out
    assert money(late.total_cents) in out
    assert money(late.total_cents) != "49.50"


# req: R07
def test_fee_line_comes_after_the_concession():
    late = annual_bill(PLAIN, CARD, 2026, paid_on=VERY_LATE)
    assert late.lines[-1].cents > 0
    assert late.lines[-2].cents < 0


# req: R07
def test_fee_line_is_last():
    plot = Plot("B2", 30, raised=True, tap=True)
    on_time = annual_bill(plot, ANN, 2026, paid_on=EARLY)
    late = annual_bill(plot, ANN, 2026, paid_on=VERY_LATE)
    assert late.lines[:-1] == on_time.lines
    assert late.lines[-1] not in on_time.lines
