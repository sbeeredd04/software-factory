"""Independent outcomes, deadline accounting and the trial's acceptance rule."""
import importlib.util
import json
import subprocess
import sys
import time
from pathlib import Path

import pytest

STUDY = Path(__file__).resolve().parents[1] / "docs/paper/research/delivery"


def load(name):
    spec = importlib.util.spec_from_file_location("delivery_" + name, STUDY / (name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


score = load("score")


def test_last_observation_at_or_before_cutoff():
    steps = [{"ns": sec * 10**9 + offset, "credit": credit, "total": 3}
             for sec, offset, credit in [(60, 0, 2), (60, 1, 3), (132, 0, 0), (240, 0, 1)]]
    result = score.summarize(steps)
    assert result["scores"] == [2, 3, 0, 1]
    assert result["first_complete_ns"] == 60 * 10**9 + 1
    assert score.summarize([])["scores"] == [0] * 4
    with pytest.raises(ValueError):
        score.summarize(list(reversed(steps)))
    with pytest.raises(ValueError):
        score.summarize([dict(steps[-1], ns=240 * 10**9 + 1)])


def test_replay_detects_edited_snapshot(tmp_path):
    name = "0" * 64
    (tmp_path / (name + ".json")).write_text("{}")
    with pytest.raises(ValueError, match="snapshot changed"):
        score.replay(tmp_path, {"commits": [{"ns": 5, "snapshot": name}]}, tmp_path)


def test_broken_protected_or_submitted_behavior_cancels_new_credit(tmp_path):
    (tmp_path / "repo").mkdir()
    test = "import unittest, app\nclass {}(unittest.TestCase):\n    def test_it(self): self.assertTrue(app.{})\n"
    original = {"test_old.py": test.format("Existing", "smoke")}
    (tmp_path / "repo" / "test_old.py").write_text(original["test_old.py"])
    (tmp_path / "oracle.py").write_text(test.format("Legacy", "legacy") + test.format("Outcome01", "new"))
    for failure in ("none", "legacy", "smoke", "submitted"):
        body = "legacy = smoke = submitted = new = True\n" + failure + " = False\n"
        submitted = {**original, "app.py": body, "test_new.py": test.format("New", "submitted")}
        if failure == "smoke":
            submitted["test_old.py"] = ""
        result = score.score(tmp_path, submitted)
        assert result["passed"] == ["Outcome01"]
        assert result["credit"] == int(failure == "none")
        if failure == "smoke":
            assert result["submitted"] and not result["original"]


def test_retention_requires_no_final_loss_on_either_product(monkeypatch):
    monkeypatch.setitem(sys.modules, "score", score)
    compare = load("study").compare
    products = {p: {a: {"scores": [0, 1, 1, 2], "observations": [{"legacy": True, "original": True}]}
                    for a in ("sstack", "candidate", "pstack")} for p in ("dispatch", "kiosk")}
    change = products["dispatch"]["candidate"]
    assert not compare(products)["retain_for_further_testing"]
    change["scores"][0] = 1
    assert compare(products)["retain_for_further_testing"]
    change["observations"][0]["legacy"] = False
    assert not compare(products)["retain_for_further_testing"]
    change["observations"][0]["legacy"] = True
    change["scores"][-1] -= 1
    products["kiosk"]["candidate"]["scores"][-1] += 1
    assert not compare(products)["retain_for_further_testing"]


def test_shared_stopwatch_reading(tmp_path):
    clock = [sys.executable, "-B", "clock.py"]
    (tmp_path / "clock.py").write_bytes((STUDY / "clock.py").read_bytes())
    subprocess.run(clock, cwd=tmp_path, check=True)
    path = tmp_path / "clock.json"
    start = json.loads(path.read_text())["start_ns"]
    assert abs(time.time_ns() - start) < 10**10
    out = subprocess.check_output(clock, cwd=tmp_path, text=True)
    assert json.loads(path.read_text())["start_ns"] == start
    assert 0 < float(out.split()[1][:-2]) < 10


def test_differential_audit_catches_an_unchanged_return_with_a_broken_total(monkeypatch):
    monkeypatch.setitem(sys.modules, "score", score)
    audit = load("preservation")
    path = STUDY / "fixtures/rental/repo/app.py"
    base, changed = audit.load(path), audit.load(path)
    old_total = changed.Shop.total
    changed.Shop.total = lambda self: old_total(self) + 1
    result = audit.audit(base, changed, "rental")
    assert result["differences"] == result["calls"] == 2500
    assert result["first_difference"]["step"] == 1


def test_composed_backlog_preserves_original_outcome_and_smoke_tests(monkeypatch, tmp_path):
    monkeypatch.setitem(sys.modules, "score", score)
    monkeypatch.setitem(sys.modules, "capture", load("capture"))
    bundle = load("bundle")
    monkeypatch.setitem(sys.modules, "bundle", bundle)
    overload = load("overload")
    bundle.build(tmp_path)
    origin = {p.name: p.read_text() for p in (tmp_path / "repo").glob("*.py")}
    result = overload.combined_score(tmp_path, origin)
    assert result["total"] == 26
    assert result["credit"] == 0
    assert not any(result["passed"].values())
    assert result["submitted"] and result["original"] and all(result["legacy"].values())
