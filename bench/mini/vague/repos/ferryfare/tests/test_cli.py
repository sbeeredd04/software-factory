from ferryfare.cli import main


def test_quote_prints_ticket(capsys):
    assert main(["quote", "HAV", "TAR", "--adult", "2"]) == 0
    out = capsys.readouterr().out
    assert "Havenmouth" in out
    assert "18.00" in out
    assert "code HAV-TAR-2P" in out


def test_next_prints_times(capsys):
    assert main(["next", "HAV", "--at", "2027-03-01T08:00"]) == 0
    assert "HAV 09:10 -> GUL 09:40" in capsys.readouterr().out


def test_ports(capsys):
    assert main(["ports"]) == 0
    assert "OSP  Ospry Point" in capsys.readouterr().out


def test_unknown_port(capsys):
    assert main(["quote", "XXX", "TAR", "--adult", "1"]) == 2
