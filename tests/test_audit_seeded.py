"""Model-free seeded-defect test for audit kinds comments, docs and deadcode.

Pass bar: recall of planted defects at least 0.8 per kind, no look-alike flagged, and no
finding outside the labels (doubt candidates aside).
"""

from __future__ import annotations

from pathlib import Path

import pytest

import seeded_audit
from conftest import run_cli

KINDS = ("comments", "docs", "deadcode")


@pytest.fixture(scope="module")
def seeded(tmp_path_factory) -> tuple[Path, dict[str, set[tuple[str, int]]]]:
    root = seeded_audit.build(tmp_path_factory.mktemp("seeded") / "repo")
    flagged = {}
    for kind in KINDS:
        code, data, raw = run_cli(root, "audit", "collect", kind)
        assert code == 0, raw
        flagged[kind] = {(f["path"], f["line"]) for f in data["findings"]}
    return root, flagged


def _labels(root: Path, labels: list, kind: str) -> set[tuple[str, int]]:
    return {(path, line) for k, path, line in seeded_audit.resolve(root, labels) if k == kind}


@pytest.mark.parametrize("kind", KINDS)
def test_recall_of_planted_defects_is_at_least_0_8(seeded, kind):
    root, flagged = seeded
    planted = _labels(root, seeded_audit.PLANTED, kind)
    recall = len(planted & flagged[kind]) / len(planted)
    assert recall >= 0.8, sorted(planted - flagged[kind])


@pytest.mark.parametrize("kind", KINDS)
def test_no_look_alike_is_flagged(seeded, kind):
    root, flagged = seeded
    assert not _labels(root, seeded_audit.LOOK_ALIKES, kind) & flagged[kind]


@pytest.mark.parametrize("kind", KINDS)
def test_every_finding_is_a_planted_defect(seeded, kind):
    root, flagged = seeded
    assert flagged[kind] <= _labels(root, seeded_audit.PLANTED, kind)
