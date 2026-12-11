"""Fixtures for the libloan acceptance tests. Only the public contract in spec.md is used."""
import pytest

BOOKS = [("111", "Tides of Amber", 1), ("222", "Copper Orchard", 2), ("333", "Bell Harbor", 1), ("444", "Salt Lantern", 1)]
MEMBERS = [("m1", "Rin Calloway"), ("m2", "Odo Varga"), ("m3", "Pell Marsh")]


@pytest.fixture
def lib(tmp_path, capsys):
    """Run the command line on a fresh data file; returns (exit code, stdout lines)."""
    from libloan.cli import main

    db = tmp_path / "library.json"

    def run(*args):
        code = main(["--db", str(db), *args])
        out = capsys.readouterr().out
        return code, [line.rstrip() for line in out.strip().splitlines()]

    run.db = db
    return run


@pytest.fixture
def seeded(lib):
    """Four books (222 has two copies) and three members."""
    for isbn, title, copies in BOOKS:
        assert lib("add-book", isbn, title, "--copies", str(copies))[0] == 0
    for member, name in MEMBERS:
        assert lib("add-member", member, name)[0] == 0
    return lib
