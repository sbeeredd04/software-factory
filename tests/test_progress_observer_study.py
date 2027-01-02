"""Lock the labels and compare both observers with the original trace-level report."""
import hashlib
import json
import runpy
import subprocess
import sys
from collections import Counter

from conftest import REPO

STUDY = REPO / "docs" / "paper" / "research" / "progress-observer"
FROZEN = "09131c93413e8943b09a46552df27cb1c5eee515d030a436b3c1583d5f383b5e"


def test_replay_frozen_observers():
    raw = (STUDY / "cases.json").read_bytes()
    assert hashlib.sha256(raw).hexdigest() == FROZEN
    output = subprocess.check_output(
        [sys.executable, "-IB", str(STUDY / "replay.py")], timeout=30,
    )
    assert output == (STUDY / "results.json").read_bytes()
    report = json.loads(output)
    assert report["cases_sha256"] == FROZEN
    assert report["current"]["observer_sha256"] == hashlib.sha256(
        (STUDY / "observer.py.txt").read_bytes()
    ).hexdigest()
    traces = json.loads(raw)["traces"]
    labels = {row["id"]: row["expected"] for row in traces}
    assert len(labels) == len(traces) == 25
    assert Counter(labels.values()) == {"continue": 14, "redirect": 8, "unknown": 3}
    for name in ("baseline", "current"):
        rows = report[name]["results"]
        assert [row["id"] for row in rows] == list(labels)
        assert Counter(row["category"] for row in rows) == report[name]["counts"]
        alerts = {row["id"] for row in rows if row["signals"]}
        misses = {case for case in labels if labels[case] == "redirect"} - alerts
        assert misses == {"semantic-loop"}
        false_alarms = {case for case in alerts if labels[case] == "continue"}
        assert false_alarms == ({"two-controls", "changed-build"} if name == "baseline" else {"changed-build"})
        assert {row["id"] for row in rows if row["category"] == "unknown"} == {
            "retry-or-replay", "unclear-control", "missing-order",
        }


def test_live_observer_on_both_frozen_trace_sets():
    replay = runpy.run_path(str(STUDY / "replay.py"))
    source = REPO / "plugins" / "factory" / "factory_cli" / "progress.py"
    for name, receipt in (("cases", "results.json"), ("transfer", "transfer-results.json")):
        _, traces = replay["frozen_cases"](name)
        actual = replay["score"](source, traces)
        expected = json.loads((STUDY / receipt).read_bytes())["current"]
        assert actual["observer_sha256"] == hashlib.sha256(source.read_bytes()).hexdigest()
        assert actual["results"] == expected["results"]


def test_only_the_pair_of_controls_changed():
    report = json.loads((STUDY / "results.json").read_bytes())
    changed = [(old, new) for old, new in zip(
        report["baseline"]["results"], report["current"]["results"], strict=True
    ) if old != new]
    assert changed == [(
        {"category": "false_alarm", "id": "two-controls", "signals": ["repeated_evidence"]},
        {"category": "quiet", "id": "two-controls", "signals": []},
    )]


def test_unseen_trace_labels_are_separate_from_development_examples():
    report = subprocess.check_output([sys.executable, "-IB", str(STUDY / "replay.py"), "--transfer"])
    assert report == (STUDY / "transfer-results.json").read_bytes()
    data = json.loads(report)
    assert data["cases_sha256"] == "7df07059ec9872d71d5d63a019e0d756258d4264d7ea54bb5b605ef879f2833e"
    traces = json.loads((STUDY / "transfer.json").read_bytes())["traces"]
    assert len(traces) == 16
    assert Counter(t["expected"] for t in traces) == {"redirect": 6, "continue": 7, "unknown": 3}
    for version in ("baseline", "current"):
        assert data[version]["counts"] == {"hit": 2, "miss": 4, "false_alarm": 2, "quiet": 5, "unknown": 3}
