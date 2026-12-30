"""Recount the continuation experiment without issuing a Stop event."""
import json
from pathlib import Path
import subprocess
import sys

import pytest

ROOT = Path(__file__).resolve().parents[1] / "docs" / "paper" / "research" / "signal"


@pytest.fixture(scope="module")
def report():
    run = subprocess.run([sys.executable, "-B", str(ROOT / "replay.py")],
                         text=True, capture_output=True, timeout=15)
    assert run.returncode == 0, run.stderr
    return json.loads(run.stdout)


def test_progress_decisions_retain_both_error_classes(report):
    for name, control, proposal in [("first", (6, 4, 2), (8, 3, 1)),
                                    ("external", (10, 4, 0), (11, 3, 0)),
                                    ("combined", (16, 8, 2), (19, 6, 1))]:
        for method, expected in (("actual", control), ("proposed", proposal), ("fallback", proposal)):
            counts = report[name]["counts"][method]
            assert counts["unknown"] == counts["unscorable"] == 0
            assert (counts["correct"], counts["missed_work"], counts["extra_turn"]) == expected
        assert report[name]["always_continue"] == proposal[0]


def test_a_net_gain_can_hide_a_premature_stop_on_each_project(report):
    assert report["first"]["losses"] == ["repeat"]
    assert report["first"]["fixes"] == ["parser", "calibrate", "submit"]
    assert report["external"]["losses"] == ["reprint"]
    assert report["external"]["fixes"] == ["crossbox", "number"]


def test_equal_signals_can_require_opposite_actions(report):
    assert report["first"]["finite"]["errors"] == 3
    assert report["external"]["finite"]["errors"] == 2
    pooled = report["combined"]["finite"]
    assert (pooled["rules"], pooled["errors"]) == (64, 6)
    assert {(row["request"], row["reason"], row["continue"], row["stop"])
            for row in pooled["conflicts"]} == {
                (False, "no_delta", 4, 5), (True, "no_delta", 2, 1), (True, "receipt", 1, 1)}


def test_cost_of_the_saved_pairs_includes_large_outliers(report):
    for name, size in [("small", 2479), ("large", 264623)]:
        result = report[name]
        assert result["pairs"] == 30
        assert result["bytes"]["max"] == size
        assert not result["abstentions"] and not result["cap_hits"]
        assert result["added_ns"]["p95"] < 50_000_000
    assert report["large"]["added_ns"]["max"] > 50_000_000


def test_recorded_boundary_checks_preserve_unknowns_and_counterexamples():
    saved = json.loads((ROOT / "boundaries.json").read_text())["checks"]
    for key in ("missing", "unreadable", "unstable", "symlink", "hardlink", "wrong_claim",
                "oversize_notes", "over_cap", "unsafe_branch", "expired_claim"):
        assert saved[key]["outcome"] == "unknown"
    assert saved["exact_cap"]["bytes"] == 1024 * 1024
    # Retain the prototype failures that prevent using it in a live hook.
    assert saved["malformed_expiry"]["outcome"] == "no_delta"
    assert saved["notes_stat_invisible"]["outcome"] == "no_delta"
    assert saved["loop"]["outcome"] == "raised RuntimeError"


def test_disposable_git_and_observer_ignore_foreign_repository_settings(tmp_path, monkeypatch):
    import os

    other = tmp_path / "other"
    local = tmp_path / "local"
    for folder, branch in ((other, "other"), (local, "factory/task")):
        git = folder / ".git"
        (git / "objects").mkdir(parents=True)
        (git / "refs").mkdir()
        (git / "HEAD").write_text("ref: refs/heads/" + branch + "\n", encoding="utf-8")
    monkeypatch.setenv("GIT_DIR", str(other / ".git"))
    monkeypatch.setenv("GIT_COMMON_DIR", str(other / ".git"))
    monkeypatch.setenv("GIT_INDEX_FILE", str(other / "index"))
    monkeypatch.setenv("GIT_WORK_TREE", str(other))
    script = """
import os
import sys
from pathlib import Path
import runner

root = Path(sys.argv[1]).resolve()
original = dict(os.environ)
gitdir = runner.command(root, "git", "rev-parse", "--absolute-git-dir")
assert Path(gitdir.strip()).resolve() == root / ".git"
index = runner.command(root, "git", "rev-parse", "--git-path", "index")
assert (root / index.strip()).resolve() == root / ".git/index"

def fake_sample(path, trusted, criterion):
    import subprocess
    return subprocess.check_output(["git", "branch", "--show-current"], cwd=path).strip()
runner._sample = fake_sample
assert runner.sample(root, [], "") == b"factory/task"
assert dict(os.environ) == original
"""
    result = subprocess.run([sys.executable, "-B", "-c", script, str(local)], cwd=ROOT,
                            capture_output=True, text=True, timeout=15, env=os.environ.copy())
    assert result.returncode == 0, result.stderr
