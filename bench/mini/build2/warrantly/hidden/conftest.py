"""Fixtures for the warrantly acceptance tests. Only the public contract is used.

The tests call the documented entry point warrantly.cli.main(argv) in-process. Each call starts
from a fresh import of the package, as a separate `python -m warrantly` run would, so module
state does not carry over between calls and a stream bound at import time is the one being
captured. A SystemExit raised inside main (for example by argparse on a usage mistake) is read
as the exit code it carries, as the command line would report it.
"""
import importlib
import json
import sys

import pytest


def pytest_configure(config):
    config.addinivalue_line("markers", "feature(id): the feature this test covers")


def _fresh_main():
    for name in [m for m in sys.modules if m == "warrantly" or m.startswith("warrantly.")]:
        del sys.modules[name]
    return importlib.import_module("warrantly.cli").main


def _exit_code(exc: SystemExit) -> int:
    if exc.code is None:
        return 0
    if isinstance(exc.code, int):
        return exc.code
    return 1


@pytest.fixture
def wl(tmp_path, capsys):
    """Run the command line on a fresh data file; returns (exit code, stdout lines)."""
    db = tmp_path / "warrantly.json"

    def run(*args):
        capsys.readouterr()
        main = _fresh_main()
        try:
            code = main(["--db", str(db), *args])
        except SystemExit as exc:
            code = _exit_code(exc)
        sys.stdout.flush()
        out = capsys.readouterr().out
        return code, [line.rstrip() for line in out.strip().splitlines()]

    run.db = db
    run.data = lambda: json.loads(db.read_text())
    return run


@pytest.fixture
def shop(wl):
    """Three models (12, 6 and 1 months) and three parts."""
    for args in (("KX1", "Kettle X1", "--months", "12"), ("BL2", "Blender 2", "--months", "6"),
                 ("TS3", "Toaster 3", "--months", "1")):
        assert wl("add-model", *args)[0] == 0
    for part, price in (("LID", "12.50"), ("FUSE", "3.20"), ("MOTOR", "60.00")):
        assert wl("add-part", part, price)[0] == 0
    return wl
