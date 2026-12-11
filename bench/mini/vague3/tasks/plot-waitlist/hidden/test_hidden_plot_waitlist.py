from datetime import date

import pytest

from plotshare import store
from plotshare.cli import main
from plotshare.model import Application, Member, Plot
from plotshare.waitlist import offer, ordered

NAMES = {1: "Ann Lee", 2: "Bo Chan", 3: "Cy Park", 4: "Di Ross", 5: "Ed Wu", 6: "Flo Kay"}


def write_data(folder, rows):
    (folder / "plots.csv").write_text("code,area_m2,raised,tap\nA1,20,no,no\nR1,25,yes,no\n")
    members = "".join(f"{n},{name},,no\n" for n, name in NAMES.items())
    (folder / "members.csv").write_text("number,name,plot,concession\n" + members)
    (folder / "waitlist.csv").write_text("member,applied,wants_raised\n" + "".join(r + "\n" for r in rows))


def loaded(folder):
    return store.load_waitlist(folder), store.load_members(folder)


# req: R01
def test_waitlist_runs_in_date_order_across_years(tmp_path):
    write_data(tmp_path, ["1,02/11/2025,no", "2,14/03/2025,no", "3,20/01/2024,no"])
    apps, _ = loaded(tmp_path)
    assert [app.member for app in ordered(apps)] == [3, 2, 1]


# req: R01
def test_offer_goes_to_the_longest_waiting(tmp_path):
    write_data(tmp_path, ["1,09/12/2025,no", "2,10/06/2025,no"])
    apps, members = loaded(tmp_path)
    assert offer(apps, Plot("A1", 20), members).member == 2


# req: R02
def test_dates_are_read_day_first(tmp_path):
    write_data(tmp_path, ["1,04/05/2025,no"])
    apps, _ = loaded(tmp_path)
    assert apps[0].applied == date(2025, 5, 4)


# req: R03
def test_same_day_goes_by_member_number():
    day = date(2025, 2, 1)
    apps = [Application(5, day), Application(2, day), Application(4, date(2025, 1, 15))]
    assert [app.member for app in ordered(apps)] == [4, 2, 5]


# req: R04
def test_offer_skips_plot_holders():
    members = {1: Member(1, "Ann Lee", "A1"), 2: Member(2, "Bo Chan")}
    apps = [Application(1, date(2024, 1, 5)), Application(2, date(2025, 1, 5))]
    assert offer(apps, Plot("C3", 20), members).member == 2


# req: R04
def test_nobody_offered_when_only_holders_wait():
    members = {1: Member(1, "Ann Lee", "A1")}
    assert offer([Application(1, date(2024, 1, 5))], Plot("C3", 20), members) is None


# req: R05
def test_raised_preference_still_applies(tmp_path):
    write_data(tmp_path, ["1,20/01/2024,yes", "2,02/11/2025,no", "3,14/03/2025,no"])
    apps, members = loaded(tmp_path)
    assert offer(apps, Plot("A1", 20), members).member == 3
    assert offer(apps, Plot("R1", 25, raised=True), members).member == 1


# req: R06
def test_waitlist_command_prints_date_order(tmp_path, capsys):
    write_data(tmp_path, ["1,02/11/2025,no", "2,14/03/2025,no", "3,20/01/2024,no"])
    assert main(["--data", str(tmp_path), "waitlist"]) == 0
    lines = [line for line in capsys.readouterr().out.splitlines() if line.strip()]
    assert lines[0].startswith("1.") and "Cy Park" in lines[0]
    assert lines[2].startswith("3.") and "Ann Lee" in lines[2]


# req: R07
def test_bad_date_names_the_line(tmp_path):
    write_data(tmp_path, ["1,14/03/2025,no", "2,2025-03-14,no"])
    with pytest.raises(ValueError, match="line 3"):
        store.load_waitlist(tmp_path)
