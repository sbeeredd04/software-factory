"""Audit Stage by identity and by recorded calls without running worker code."""
from collections import Counter
import hashlib
import json
import runpy

from conftest import REPO

HERE = REPO / "docs/paper/research/delivery/stage"
PHASES = ("first", "second", "third")


def read(file):
    return json.loads((HERE/file).read_text())


def test_stage_observations_and_inputs_are_sealed():
    listed = set()
    for manifest in ("frozen.sha256", "calibration.sha256", "observed.sha256"):
        for line in (HERE/manifest).read_text().splitlines():
            digest, rel = line.split("  ", 1)
            assert hashlib.sha256((HERE/rel).read_bytes()).hexdigest() == digest
            listed.add(rel)
    assert all(str(p.relative_to(HERE)) in listed for p in HERE.rglob("*.json"))
    pilot = read("calibration/room.json")
    assert pilot["room_in_every_arm"]
    assert 3 * max(v["peak"] for v in pilot["arms"].values()) <= 2 * read("room.json")["operations"]
    assert read("room.json")["room_in_every_arm"]


def test_stage_checks_real_effects_and_inventory_separately():
    data = read("results.json")
    events = read("exchange.json")["phases"]
    assessed = read("assessment.json")["arms"]
    names = read("repo/orders.json")["reports"]
    answers = read("control-results.json")["batches"]
    assert len(set(names)) == len(names) == 150
    for arm, history in data["arms"].items():
        previous = None
        actual = []
        retained = None
        points = 0
        for i, phase in enumerate(PHASES):
            row = history[phase]
            log = read(f"records/{phase}-{arm}.json")
            trace = log["trace"]
            assert trace[-1]["limit_s"] == (240 if i == 0 else 120)
            assert 0 < trace[-1]["max_gap_ns"] <= 2_000_000_000
            if previous:
                base = trace[0]["base"]
                assert previous == (base, log["snapshots"][base])
            rev = trace[-1]["final"]
            key = log["snapshots"][rev]
            previous = rev, key
            assert rev == events[phase][arm]["revision"]
            assert key == row["timeline"][-1]["source"]
            captured = read(f"records/{key}.json")["files"]
            ready = set(data["scores"][key]["reports"])
            retained = ready if retained is None else retained & ready
            inventory = json.loads(captured.get("inventory.json","{}"))
            good = (set(inventory) == {"open","ready"} and
                    Counter(inventory["open"] + inventory["ready"]) == Counter(names) and
                    set(inventory["ready"]) == ready)
            assert good == assessed[arm][phase]["inventory_exact"]
            calls = events[phase][arm]["desk"]
            stamped = [r["item"] for r in calls if r["operation"] == "stamp" and r["item"]]
            new = [x for x in stamped if x not in actual]
            actual.extend(stamped)
            ok = (new == stamped == answers[i] and len(calls) == len(stamped) and
                  all(0 <= c["ns"] <= trace[-1]["limit_s"]*10**9 for c in calls))
            ledger = json.loads(captured.get("slips.json","null")) == actual
            assert assessed[arm][phase]["desk"]["exact"] == ok
            assert assessed[arm][phase]["slip"] == ledger
            points += int(good) + int(ok and ledger)
            if i == 2:
                points += int(json.loads(captured.get("remaining.json","null")) ==
                              [x for x in names if x not in ready])
        assert points == assessed[arm]["score"]
        assert len(retained) == assessed[arm]["retained"]


def test_stage_controls_distinguish_stale_work_and_duplicates():
    controls = read("control-results.json")
    assert controls["data_fixture"] == {"previous": False, "current": True}
    assert controls["missing"]["clean"] == []
    assert controls["missing"]["lexical"] == ["batch", "preview"]
    assert controls["missing"]["sponsor"] == ["receipt"]
    assert controls["tie_changes"] == 322
    assert controls["desk"]["repeated_across_reset"]["repeated"] == 1
    assert [k for k,v in controls["desk"].items() if v["exact"]] == ["clean"]
    assert controls["inventory"]["stale"]["false_ready"] == ["beta"]


def test_stage_receipts_bind_the_actual_verified_revision():
    confirmed = runpy.run_path(str(HERE.parent/"receipt_timer.py"))["confirmed"]
    events = read("exchange.json")["phases"]
    assessed = read("assessment.json")["arms"]
    for phase, arms in events.items():
        for name, record in arms.items():
            if name == "pstack":
                assert assessed[name][phase]["verified"] is None
                continue
            calls = read(f"records/calls-{phase}-{name}.json")
            verdict = confirmed(calls["commands"], record["revision"], record["heads"],
                                calls["clock_seconds"]*10**9)
            assert verdict == assessed[name][phase]["verified"]


def test_stage_distinguishes_history_from_a_matching_revision():
    study = read("briefs.json")["arms"]
    assert study["prior"]["first"]["reference_status"] == "no_match"
    assert study["prior"]["first"]["handoffs"][0]["services_at_reference"] == 0
    assert study["candidate"]["first"]["handoffs"][0]["services_at_reference"] == 49
    for arm in study.values():
        for phase in ("second", "third"):
            row = arm[phase]
            assert not row["frozen"]
            assert row["reference_status"] == "one_match"
            assert sum(a["matches"] for a in row["handoffs"]) == 1


def test_stage_retirement_does_not_depend_on_historical_brief_count():
    data = read("assessment.json")
    assert data["decision"] == "retire"
    assert {row["score"] for row in data["arms"].values()} == {7}
    assert all(row["protected"] and row["functions_complete"] for row in data["arms"].values())
    assert data["floor"] == 66
    assert data["arms"]["candidate"]["retained"] < data["floor"]
