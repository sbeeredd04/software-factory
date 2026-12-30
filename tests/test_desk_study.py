"""The replay runs only reviewed source snapshots. No agent or network is involved."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys


DESK = Path(__file__).resolve().parents[1] / "docs/paper/research/desk"


def test_frozen_loan_desk_inputs():
    for line in (DESK / "frozen.sha256").read_text().splitlines():
        digest, name = line.split()
        assert hashlib.sha256((DESK / name).read_bytes()).hexdigest() == digest


def test_loan_desk_replay():
    report = subprocess.check_output([sys.executable, "-B", str(DESK / "replay.py")])
    assert report == (DESK / "results.json").read_bytes()
    rows = json.loads(report)["rows"]
    assert set(rows) == {"first", "latest", "absent", "conflict", "revised"}
    for group in rows.values():
        assert set(group) == {"plain", "sstack", "pstack", "three"}
        for result in group.values():
            assert result["asked_before_edit"] != result["submitted"]
            if result["submitted"]:
                assert result["cases"] == 18
                assert result["errors"]["legacy"] == result["errors"]["mutation"] == 0
                assert len(result["accepted"]) == 1
    for case, expected in (("first", "first"), ("latest", "latest"), ("revised", "latest")):
        assert all(r["accepted"] == [expected] for r in rows[case].values())
    assert all(r["asked_before_edit"] for r in rows["conflict"].values())
    assert {a for a, r in rows["absent"].items() if r["asked_before_edit"]} == {"three", "sstack"}
