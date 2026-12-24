"""Model-free seeded-defect test for audit kinds comments, docs and deadcode.

Two seeded repos: `seeded_audit` (the first rules) and `seeded_audit_v2` (the causes a blind
recall test found). Pass bar per repo and kind: recall of planted defects at least 0.8, no
look-alike flagged, and no candidate outside the labels. Labels in each seed's MODEL_ONLY are
reading-class defects for the model read and are not scored.
"""

from __future__ import annotations

from pathlib import Path
from types import ModuleType

import pytest

import seeded_audit
import seeded_audit_v2
from conftest import run_cli

KINDS = ("comments", "docs", "deadcode")
SEEDS = {"v1": seeded_audit, "v2": seeded_audit_v2}


@pytest.fixture(scope="module", params=sorted(SEEDS))
def seeded(request, tmp_path_factory) -> tuple[Path, ModuleType, dict[str, set[tuple[str, int]]]]:
    module = SEEDS[request.param]
    root = module.build(tmp_path_factory.mktemp("seeded") / "repo")
    flagged = {}
    for kind in KINDS:
        code, data, raw = run_cli(root, "audit", "collect", kind)
        assert code == 0, raw
        flagged[kind] = {(f["path"], f["line"]) for f in data["candidates"]}
    return root, module, flagged


def _labels(root: Path, labels: list, kind: str) -> set[tuple[str, int]]:
    return {(path, line) for k, path, line in seeded_audit.resolve(root, labels) if k == kind}


@pytest.mark.parametrize("kind", KINDS)
def test_recall_of_planted_defects_is_at_least_0_8(seeded, kind):
    root, module, flagged = seeded
    planted = _labels(root, module.PLANTED, kind)
    recall = len(planted & flagged[kind]) / len(planted)
    assert recall >= 0.8, sorted(planted - flagged[kind])


@pytest.mark.parametrize("kind", KINDS)
def test_no_look_alike_is_flagged(seeded, kind):
    root, module, flagged = seeded
    assert not _labels(root, module.LOOK_ALIKES, kind) & flagged[kind]


@pytest.mark.parametrize("kind", KINDS)
def test_every_finding_is_a_planted_defect(seeded, kind):
    root, module, flagged = seeded
    assert flagged[kind] <= _labels(root, module.PLANTED, kind)
