from hivelog.cli import main


def test_health_command(log_file, capsys):
    assert main(["--log", str(log_file), "health"]) == 0
    out = capsys.readouterr().out
    assert "A1" in out and "B2" in out


def test_harvest_command(log_file, capsys):
    assert main(["--log", str(log_file), "harvest", "--year", "2027"]) == 0
    assert "season total: 20.5 kg" in capsys.readouterr().out


def test_harvest_csv_command(log_file, capsys):
    assert main(["--log", str(log_file), "harvest-csv"]) == 0
    assert capsys.readouterr().out.startswith("hive,date,kg\n")


def test_missing_log_is_empty(tmp_path, capsys):
    assert main(["--log", str(tmp_path / "none.jsonl"), "health"]) == 0
    assert "no inspections" in capsys.readouterr().out
