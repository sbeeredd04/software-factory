from pathlib import Path

import pytest

from plotshare import store
from plotshare.cli import main

DATA = Path(__file__).resolve().parent.parent / "data"


def write(folder: Path, waitlist: str) -> None:
    (folder / "plots.csv").write_text("code,area_m2,raised,tap\nA1,20,no,no\nB1,30,yes,yes\n")
    (folder / "members.csv").write_text(
        "number,name,plot,concession\n1,Ann Lee,A1,no\n2,Bo Chan,B1,no\n3,Cy Park,,no\n4,Di Ross,,no\n")
    (folder / "waitlist.csv").write_text("member,applied,wants_raised\n" + waitlist)


def test_sample_data_loads():
    assert len(store.load_plots(DATA)) == 5
    assert store.load_members(DATA)[2].concession
    assert len(store.load_waitlist(DATA)) == 3


def test_bad_area_names_the_line(tmp_path):
    write(tmp_path, "")
    (tmp_path / "plots.csv").write_text("code,area_m2,raised,tap\nA1,20,no,no\nA2,big,no,no\n")
    with pytest.raises(ValueError, match="plots.csv line 3"):
        store.load_plots(tmp_path)


def test_parse_date_is_day_first():
    assert store.parse_date("04/05/2025").month == 5


def test_bill_command(tmp_path, capsys):
    write(tmp_path, "")
    assert main(["--data", str(tmp_path), "bill", "2", "--season", "2026"]) == 0
    out = capsys.readouterr().out
    assert "64.50" in out
    assert "Due 01/03/2026" in out


def test_bill_for_member_without_plot(tmp_path, capsys):
    write(tmp_path, "")
    assert main(["--data", str(tmp_path), "bill", "3", "--season", "2026"]) == 2


def test_waitlist_command(tmp_path, capsys):
    write(tmp_path, "3,03/01/2025,no\n4,05/02/2025,yes\n")
    assert main(["--data", str(tmp_path), "waitlist"]) == 0
    lines = capsys.readouterr().out.splitlines()
    assert lines[0].startswith("1. Cy Park")
    assert lines[1] == "2. Di Ross (member 4), raised beds"


def test_offer_command(tmp_path, capsys):
    write(tmp_path, "3,03/01/2025,no\n4,05/02/2025,yes\n")
    assert main(["--data", str(tmp_path), "offer", "B1"]) == 0
    assert "Cy Park" in capsys.readouterr().out
