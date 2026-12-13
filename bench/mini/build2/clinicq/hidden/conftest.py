"""Shared fixtures for the clinicq acceptance tests. Only the documented interface is used."""
import json
import sys

import pytest

PATIENTS = [("P1", "Ada Moss"), ("P2", "Bo Lind"), ("P3", "Cy Hart"), ("P10", "Di Okoro")]


def pytest_configure(config):
    config.addinivalue_line("markers", "feature(fid): the feature (F1, F2, ...) a test belongs to")


def pytest_collection_modifyitems(config, items):
    for item in items:
        marks = [mark.args[0] for mark in item.iter_markers("feature")]
        if len(marks) != 1:
            raise pytest.UsageError(f"{item.nodeid} needs exactly one feature marker")
        item.user_properties.append(("feature", marks[0]))


@pytest.fixture
def cq(tmp_path, capsys):
    """Run the command line on a fresh data file; returns (exit code, stdout lines)."""
    # Import afresh per test so a module that keeps sys.stdout from import time still prints here.
    for name in [mod for mod in sys.modules if mod == "clinicq" or mod.startswith("clinicq.")]:
        del sys.modules[name]
    from clinicq.cli import main

    db = tmp_path / "clinic.json"

    def run(*args):
        code = main(["--db", str(db), *args])
        out = capsys.readouterr().out
        return code, [line.rstrip() for line in out.strip().splitlines()]

    run.db = db
    run.data = lambda: json.loads(db.read_text(encoding="utf-8"))
    return run


@pytest.fixture
def clinic(cq):
    """Four registered patients: P1, P2, P3 and P10, all owing nothing."""
    for pid, name in PATIENTS:
        assert cq("add-patient", pid, name)[0] == 0
    return cq
