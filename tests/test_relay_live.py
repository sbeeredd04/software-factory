"""Cross-check preserved release data without executing any worker's submission."""
import hashlib
import json
import runpy

from conftest import REPO

RESEARCH = REPO / "docs/paper/research"
LIVE = RESEARCH / "horizon/live"


def read(path):
    return json.loads((LIVE / path).read_text())


def test_relay_versions_and_observations_are_intact():
    for path in ("../frozen.sha256","frozen.sha256","reset.sha256","timing.sha256","observed.sha256"):
        manifest = LIVE / path
        for line in manifest.read_text().splitlines():
            expected, name = line.split("  ", 1)
            assert hashlib.sha256((manifest.parent/name).read_bytes()).hexdigest() == expected
    assert read("../results.json")["controls"]
    assert set(read("results.json")["slots"]) == set(read("arms.json")["slots"]) == set("ABCD")


def test_relay_does_not_impute_effort_or_expertise():
    for trial in read("results.json")["slots"].values():
        assert trial["observations"]["setup_active_s"] is None
        for release in trial["observations"]["releases"]:
            assert release["active_s"] is None and release["cost_micro_usd"] is None
        if trial["metrics"] is not None:
            assert trial["metrics"]["retained_per_active_hour"] is None
            assert trial["metrics"]["usd_per_retained"] is None
            assert trial["metrics"]["autonomous_rate"] is None


def test_relay_measures_due_work_and_checks_the_sampled_product():
    for slot, trial in read("results.json")["slots"].items():
        retained = set()
        previous = None
        for stage, (report, details) in enumerate(zip(trial["product"]["releases"],trial["diagnostics"],strict=True),1):
            saved = read(f"records/{slot}/r{stage}.json")
            clock = saved["receipt"]
            assert clock["release"] == stage == report["release"]
            if previous is not None:
                assert previous == clock["changes"][0]["head"]
            previous = clock["changes"][-1]["head"]
            digest = hashlib.sha256(saved["snapshots"][previous]["relay.py"].encode()).hexdigest()
            assert clock["sha256"] == digest == report["digest"]
            assert [r["head"] for r in clock["changes"]] == [r["head"] for r in details["sampled"]]
            first = next((r["elapsed_s"] for r in details["sampled"] if not r["failed"]), None)
            assert first == details["first_all_s"]
            assert details["sampled"][-1]["failed"] == report["failed"]
            assert report["passed"] + len(report["failed"]) == 32 + stage * 3
            retained -= set(report["failed"])
            if not report["protected_failed"]:
                retained.update(report["new_passes"])
            assert len(retained) == report["carried"]
        assert retained == set(trial["product"]["retained"])


def test_first_batch_analysis_matches_the_saved_identities():
    delivery = RESEARCH/"delivery"
    rows = runpy.run_path(str(delivery/"first_batch.py"))["measured"]()
    assert rows == json.loads((delivery/"first_batch.json").read_text())
    assert {k for k,row in rows["studies"].items() if row["same_names"]} == {"press","marina","parcel"}


def test_relay_recovery_requires_evidence_after_a_fresh_read():
    signals = read("interruptions.json")["slots"]
    sensitivity = read("sensitivity.json")
    for slot, trial in read("results.json")["slots"].items():
        log = read(f"records/{slot}/r4.json")
        handoff = signals[slot]
        assert handoff["prior_status"] == "running"
        assert handoff["cue"]["head"] == handoff["dispatched_by"]["head"]
        assert handoff["dispatched_by"]["observed_s"] <= handoff["worker_read_s"]
        first = log["replacement"][0]
        assert first["action"] == "resume" and first["seconds"] == handoff["worker_read_s"]
        delivery = next(r["seconds"] for r in log["replacement"] if "4-callback.json" in r.get("files", []))
        assert 300 < first["seconds"] < 480 <= delivery < log["receipt"]["changes"][-1]["elapsed_s"]
        assert trial["observations"]["resumed"] is True
        assert not sensitivity[slot]["at_interrupt"]["failing_tests"]["duplicate_receipt"]
        assert sensitivity[slot]["at_deadline"]["failing_tests"]["duplicate_receipt"]
        assert trial["metrics"]["recovery_s"] is None
        assert trial["metrics"]["duplicate_jobs"] is None
        assert trial["metrics"]["qualified_retained"] is None


def test_relay_valid_clock_does_not_erase_early_access():
    trial = read("results.json")["slots"]["C"]
    assert trial["clock_valid"]
    assert trial["observations"]["protocol_followed"] is False
    for stage in (2, 4):
        rows = read(f"records/C/r{stage}.json")["commands"]
        assert len([row for row in rows if row["start_ns"] > 900 * 10**9]) == 3
    report = read("handoff.json")["priority-gate"]
    assert report["brief"]["ticket"] == "quote"
    assert report["report_head"] == trial["diagnostics"][2]["sampled"][-1]["head"]
