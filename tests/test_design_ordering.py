"""Reproduce all paired archive replays with fresh, disposable factory runs."""

from hashlib import sha256
import json
import subprocess
import sys

from conftest import REPO

STUDY = REPO / "docs/paper/research/design_flow/workers"


def test_archive_order_and_counterfactual_have_identical_checks_but_different_receipts():
    archive = (STUDY / "observations.json").read_bytes()
    output = subprocess.check_output([sys.executable, "-B", str(STUDY / "ordering.py")], timeout=180)
    assert output == (STUDY / "ordering.json").read_bytes()
    report = json.loads(output)
    assert report["archive_sha256"] == sha256(archive).hexdigest()
    pairs = report["pairs"]
    assert len(pairs) == 12
    for pair, worker in zip(pairs, json.loads(archive), strict=True):
        assert (pair["id"], pair["app"], pair["arm"]) == (worker["id"], worker["case"], worker["arm"])
        assert pair["mixed_before_build"] == "baseline_changed"
        assert pair["mixed_ordinary"] == "locked"
        assert pair["separate_before_build"] == "baseline matched"
        assert len(bytes.fromhex(pair["same_lock_sha256"])) == 32
        assert pair["base"].startswith("exit 1: policy misses ")
        assert pair["submitted_policy_exit"] == 0
