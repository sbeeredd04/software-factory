from lenddesk.cli import main


def test_due(capsys):
    assert main(["due", "dvd", "2027-03-03"]) == 0
    assert "due Sat 06 Mar 2027" in capsys.readouterr().out


def test_fine_staff(capsys):
    assert main(["fine", "--due", "2027-03-01", "--returned", "2027-03-20",
                 "--member", "staff"]) == 0
    assert "fine 0.00" in capsys.readouterr().out


def test_hours(capsys):
    assert main(["hours", "2027-03-06"]) == 0
    assert "10:00-13:00" in capsys.readouterr().out


def test_hours_closed(capsys):
    assert main(["hours", "2027-12-25"]) == 0
    assert "closed" in capsys.readouterr().out


def test_bad_date(capsys):
    assert main(["due", "book", "not-a-date"]) == 2
