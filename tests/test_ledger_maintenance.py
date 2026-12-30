"""Validate study inputs and handoff history without executing worker programs."""
import hashlib
import json
from conftest import REPO

HERE = REPO / "docs/paper/research/delivery/ledger"


def test_ledger_inputs_and_collected_programs_match_manifests():
    for manifest in ("frozen.sha256", "observed.sha256"):
        for line in (HERE / manifest).read_text().splitlines():
            digest, name = line.split("  ")
            assert hashlib.sha256((HERE / name).read_bytes()).hexdigest() == digest


def test_ledger_inherits_the_deadline_commit():
    scores = json.loads((HERE / "results.json").read_bytes())
    assert set(scores["arms"]) == {"candidate", "prior", "pstack"}
    for name, phases in scores["arms"].items():
        for phase in ("first", "second"):
            row = json.loads((HERE / f"records/{name}-{phase}.json").read_text())
            trace = row["trace"]
            assert trace[-1]["final"] == phases[phase]["revision"]
            assert trace[-1]["max_gap_ns"] <= 2_000_000_000
            assert trace[-1]["limit_s"] == (240 if phase == "first" else 120)
            if phase == "second":
                assert trace[0]["base"] == phases["first"]["revision"]
            assert row["files"]["test_original.py"] == (HERE / "repo/test_original.py").read_text()
