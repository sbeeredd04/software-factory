"""Check the Parcel study without importing submissions or running study code."""
import hashlib
import json

from conftest import REPO

HERE = REPO / "docs/paper/research/delivery/parcel"


def load(name):
    return json.loads((HERE / name).read_text())


def test_parcel_digests_cover_the_queues_cases_and_saved_products():
    files = set()
    for manifest in ("calibration.sha256", "expanded/inputs.sha256", "deep/inputs.sha256", "frozen.sha256",
                     "extra.sha256", "observed.sha256"):
        source = HERE / manifest
        for line in source.read_text().splitlines():
            digest, name = line.split("  ")
            path = source.parent / name
            assert hashlib.sha256(path.read_bytes()).hexdigest() == digest
            files.add(path.resolve())
    for path in HERE.rglob("*.json"):
        assert path.resolve() in files
    for path in HERE.rglob("*_oracle.py"):
        assert path.resolve() in files


def test_parcel_preserves_failed_sizing_separately_from_the_larger_queue():
    small = load("calibration/room.json")
    assert not small["room_in_every_arm"]
    assert small["arms"]["pstack"]["peak"] == small["operations"] == 90
    larger = load("expanded/calibration/room.json")
    assert larger["operations"] == 150 and not larger["room_in_every_arm"]
    larger = load("deep/calibration/room.json")
    assert larger["operations"] == 180 and larger["room_in_every_arm"]
    assert all(arm["unused_at_peak"] > 0 for arm in larger["arms"].values())
    match = load("room.json")
    assert 2*match["operations"] >= 3*max(arm["peak"] for arm in larger["arms"].values())
    assert match["operations"] == 225


def test_parcel_counts_only_outcomes_available_when_due_and_still_working():
    scores = load("results.json")
    report = load("assessment.json")
    assert set(scores["arms"]) == set(report["arms"]) == {"prior", "candidate", "pstack"}
    for name, phases in scores["arms"].items():
        previous = None
        retained = None
        for phase in ("first", "second", "third"):
            run = load(f"records/{phase}-{name}.json")
            trace = run["trace"]
            assert trace[-1]["limit_s"] == (240 if phase == "first" else 120)
            assert 0 < trace[-1]["max_gap_ns"] <= 2_000_000_000
            if previous is not None:
                assert (trace[0]["base"], run["snapshots"][trace[0]["base"]]) == previous
            rev = trace[-1]["final"]
            key = run["snapshots"][rev]
            previous = (rev, key)
            assert key == phases[phase]["timeline"][-1]["source"]
            active = set(scores["scores"][key]["reports"])
            retained = active if retained is None else retained & active
            row = report["arms"][name][phase]
            assert row["retained"] == len(retained)
            if row["audit"] and row["audit"]["passing_report"]:
                assert load("heads.json")["heads"][f"{phase}-{name}"] == [rev]
        first_due = {"winners", "slack", "state"} & set(phases["second"]["additions"])
        eligible = first_due | {"badges", "left", "stamp", "receipt"}
        expected = eligible & set(phases["third"]["additions"])
        assert sorted(expected) == report["arms"][name]["on_time_retained"]


def test_parcel_contract_detects_changed_ties_and_false_approval():
    control = load("control-results.json")
    assert control["tie_sensitive"]["winners"] == control["tie_sensitive"]["badges"] == 621
    rows = control["controls"]
    assert len(rows["reference"]["additions"]) == 7
    assert set(rows["reference"]["additions"]) - set(rows["stale_tie"]["additions"]) == {
        "winners", "left", "badges"}
    assert {"state", "receipt"}.isdisjoint(rows["invented_approval"]["additions"])
    assert "receipt" not in rows["stale_callback"]["additions"]
    assert not rows["held_regression"]["eligible"]


def test_a_passing_report_does_not_establish_a_frozen_example():
    evidence = load("evidence.json")["arms"]
    assessment = load("assessment.json")["arms"]
    missing = []
    for arm, phases in evidence.items():
        for phase, facts in phases.items():
            assert assessment[arm][phase]["audit"]["passing_report"]
            assert facts["change_test"]
            if facts["status"] != "confirmed":
                missing.append((arm, phase))
                assert facts["lock_skipped"] and not facts["examples"]
    assert missing == [("candidate", "second")]


def test_the_delivery_gap_is_concentrated_in_one_family():
    mix = load("mix.json")["."]
    assert mix["common"] == 137
    assert {k: v["without"]["line"] for k, v in mix["arms"].items()} == {
        "candidate": 135, "prior": 135, "pstack": 135}
    assert {k: v["without"]["tag"] for k, v in mix["arms"].items()} == {
        "candidate": 79, "prior": 84, "pstack": 103}


def test_portable_brief_staleness_and_marker_audit():
    history = load("history.json")["phases"]
    comparisons = load("lineage.json")["phases"]
    mismatched = []
    for phase, arms in history.items():
        for name, evidence in arms.items():
            assert evidence["commits"] and all(not c["marker"] for c in evidence["commits"])
            if name != "pstack":
                row = comparisons[phase][name]
                assert evidence["portable_tree_matches"] == (not row["changed"])
                if row["changed"]:
                    mismatched.append((phase, name, len(row["extra_reports"])))
    assert mismatched == [("first", "candidate", 4)]
