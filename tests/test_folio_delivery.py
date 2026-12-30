"""Controls for the two cost-ordering experiments."""
import importlib.util
import json
from pathlib import Path
import re
import subprocess
import sys

import pytest

DIR = Path(__file__).resolve().parents[1] / "docs/paper/research/delivery/folio"


def load(name):
    spec = importlib.util.spec_from_file_location("folio_study_" + name, DIR / (name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_workload_matches_public_contract():
    load("replay").check_inputs()
    names = re.findall(r"^- (\w+):", (DIR / "request.md").read_text(), re.M)
    assert len(names) == len(set(names)) == 160
    for desk in ("crates", "slots", "titles", "ledger"):
        oracle = load(desk + "_oracle")
        expected = set(oracle.reference(oracle.fixtures()[0]))
        assert len(expected) == 40 and expected.issubset(names)


def test_void_is_backward_only_and_pair_specific():
    oracle = load("ledger_oracle")
    void = ("A", "x", None)
    old, new = ("A", "x", 1), ("A", "x", 4)
    keep = [("B", "x", 3), ("A", "y", 2), ("A", "x", -5), ("A", "x", 0)]
    rows = [void, old, new, *keep, void]
    assert oracle.settle(rows) == [old, *keep]
    assert oracle.settle([*rows, void, void, new]) == [*keep, new]


def test_strict_types_input_integrity_and_legacy_gate():
    replay = load("replay")
    files = {p.name: p.read_text() for p in (DIR / "repo").glob("*.py")}
    files["folio.py"] += """
def fee_total(rows):
    return len(rows) if rows else False

def fee_mirror(rows):
    rows.reverse()
    return rows

def fee_net(rows):
    return sum(r[2] for r in rows)
"""
    assert replay.evaluate(files)["reports"] == ["fee_net"]
    files["folio.py"] += """
original = journal
def journal(rows):
    return [] if len(rows) > 3 else original(rows)
"""
    result = replay.evaluate(files)
    assert result["suite"] and result["broken"] == ["journal"]
    assert result["reports"] == []


def test_snapshots_obey_cutoff_and_keep_identity():
    replay = load("replay")
    def row(names):
        return dict(reports=names, eligible=True, corrections=[], added_tests=[], test_count=2)
    scores = {"base": row([]), "early": row(["fee_net"]), "late": row(["fee_total"])}
    tick = 240 * replay.SECOND
    record = dict(release_ns=tick, max_gap_ns=replay.SECOND, commits=[
        dict(ns=tick, snapshot="early"), dict(ns=tick+1, snapshot="late")])
    summary = replay.summarize(record, scores)
    assert summary["at_240"] == summary["at_360"] == 1 and summary["clock_ok"]
    assert summary["retained"] == 0 and summary["lost"] == ["fee_net"]
    record["release_ns"] = 242 * replay.SECOND + 1
    assert not replay.summarize(record, scores)["clock_ok"]
    record["commits"].reverse()
    with pytest.raises(ValueError, match="order"):
        replay.summarize(record, scores)


@pytest.mark.parametrize("study", ["folio", "atlas"])
def test_delivery_replay(study):
    folder = DIR.parent / study
    result = subprocess.check_output([sys.executable, "-B", str(folder / "replay.py")], timeout=120)
    assert result == (folder / "results.json").read_bytes()
    assert set(json.loads(result)["arms"]) == {"prior", "candidate", "pstack"}
    breakdown = subprocess.check_output([sys.executable, "-B", str(folder / "breakdown.py")])
    assert breakdown == (folder / "breakdown.json").read_bytes()


def test_folio_loader_reproduction():
    assert load("loader").probe() == json.loads((DIR / "loader.json").read_text())


@pytest.mark.parametrize("study", ["folio", "atlas"])
def test_manuscripts_match_recorded_cutoffs(study):
    folder = DIR.parent / study
    paper = folder.parents[2]
    results = json.loads((folder / "results.json").read_text())
    labels = {"prior": "prior sstack", "pstack": "pstack", "candidate": "cost ordering"}
    for name, label in labels.items():
        events = json.loads((folder / (f"records/{name}.json")).read_text())["commits"]
        arm = results["arms"][name]
        cells = [f"{study.title()}, {label}"]
        for seconds in (60, 120, 240):
            ids = [row["snapshot"] for row in events if row["ns"] <= seconds * 10**9]
            cells.append(str(len(results["scores"][ids[-1] if ids else "base"]["reports"])))
        cells.extend([str(arm["retained"]), str(arm["corrections"])])
        assert "| " + " | ".join(cells) + " |" in (paper / "README.md").read_text().splitlines()
        assert " & ".join(cells) + r"\\" in (paper / "brief.tex").read_text().splitlines()


def test_atlas_fifo_against_forward_consumption(monkeypatch):
    folder = DIR.parent / "atlas"
    monkeypatch.syspath_prepend(str(folder / "repo"))
    monkeypatch.syspath_prepend(str(folder))
    spec = importlib.util.spec_from_file_location("atlas_grade", folder / "grade.py")
    grade = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(grade)
    count = 0
    for rows in grade.histories():
        lots = []
        for depot, ticket, delta in rows:
            if delta > 0:
                lots.append((depot, ticket, delta))
                continue
            for i, (site, ref, qty) in enumerate(lots):
                if (site, ref) == (depot, ticket) and delta < 0:
                    used = min(qty, -delta)
                    lots[i] = (site, ref, qty - used)
                    delta += used
        assert grade.settle(rows) == [lot for lot in lots if lot[2]]
        count += 1
    assert count == 824
