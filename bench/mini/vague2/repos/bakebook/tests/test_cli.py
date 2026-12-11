from bakebook.cli import main


def test_menu(capsys):
    assert main(["menu"]) == 0
    assert "Celebration cake" in capsys.readouterr().out


def test_price(capsys):
    assert main(["price", "SOUR=2", "bagu=1"]) == 0
    out = capsys.readouterr().out
    assert "2 x Sourdough loaf" in out
    assert "16.20" in out


def test_open(capsys):
    assert main(["open", "2027-03-08"]) == 0
    assert "closed" in capsys.readouterr().out


def test_bad_item(capsys):
    assert main(["price", "PIE=1"]) == 2
