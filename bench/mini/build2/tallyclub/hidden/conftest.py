"""Shared fixtures for the tallyclub acceptance tests. Only the public command line is used."""
import json

import pytest

TODAY = "2027-03-01"  # a Monday in spring
MEMBERS = [("m1", "Rin Calloway", "basic"), ("m2", "Odo Varga", "plus"), ("m3", "Pell Marsh", "elite")]


def pytest_configure(config):
    config.addinivalue_line("markers", "feature(fid): the product feature a test checks")


@pytest.fixture
def club(tmp_path, capsys):
    """Run tallyclub.cli.main on a fresh data file; returns (exit code, stdout lines)."""
    from tallyclub.cli import main

    db = tmp_path / "club.json"

    def run(*args, on=None):
        argv = ["--db", str(db), *args] + (["--on", on] if on else [])
        code = main(argv)
        out = capsys.readouterr().out
        return code, [line.rstrip() for line in out.strip().splitlines()]

    def write(payload):
        db.write_text(json.dumps(payload), encoding="utf-8")

    run.db = db
    run.read = lambda: json.loads(db.read_text(encoding="utf-8"))
    run.write = write
    return run


@pytest.fixture
def seeded(club):
    """Courts c1, c2, c3; members m1 basic, m2 plus, m3 elite, each with 40.00 credit."""
    for court in ("c1", "c2", "c3"):
        assert club("add-court", court)[0] == 0
    for member, name, tier in MEMBERS:
        assert club("join", member, name, "--tier", tier)[0] == 0
        assert club("topup", member, "40.00", on=TODAY) == (0, ["balance 40.00"])
    return club
