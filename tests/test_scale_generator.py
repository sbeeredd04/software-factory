"""Tests for the SCALE bench generator (bench/scale): determinism, the prefix property, the fixed
mix per 16-ticket block, the backlog harness's lints and layout checks, the 3-digit ticket ids,
and agreement between the oracle's expected values and the generated product code. No model.
"""
from __future__ import annotations

import collections
import hashlib
import importlib.util
import os
import subprocess
import sys
import tomllib
from pathlib import Path

import pytest

import backlog_fixtures  # noqa: F401  (puts bench/backlog and bench/mini/runner on the path)
import backlog_layout as L
import backlog_lint
import backlog_validate

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "bench" / "scale"))

import generate as G  # noqa: E402
from scale_plan import MIX  # noqa: E402


def _tree_hash(root: Path) -> str:
    digest = hashlib.sha256()
    for path in sorted(p for p in root.rglob("*") if p.is_file() and p.name != "scale.toml"):
        digest.update(path.relative_to(root).as_posix().encode())
        digest.update(path.read_bytes())
    return digest.hexdigest()


@pytest.fixture(scope="module")
def n16(tmp_path_factory) -> Path:
    out = tmp_path_factory.mktemp("scale") / "S16"
    G.generate(16, 1, out)
    return out


def _plan(n: int, seed: int = 1) -> G.Plan:
    plan = G.Plan(seed)
    plan.build(n)
    return plan


def test_same_seed_gives_the_same_tree(n16, tmp_path):
    G.generate(16, 1, tmp_path / "again")
    assert _tree_hash(tmp_path / "again") == _tree_hash(n16)


def test_same_tree_across_processes_and_hash_seeds(n16, tmp_path):
    for hash_seed in ("0", "4242"):
        env = {**os.environ, "PYTHONHASHSEED": hash_seed}
        subprocess.run([sys.executable, str(ROOT / "bench" / "scale" / "generate.py"), "--n", "16", "--seed", "1",
                        "--out", str(tmp_path / hash_seed)], check=True, capture_output=True, env=env)
    assert {_tree_hash(tmp_path / "0"), _tree_hash(tmp_path / "4242")} == {_tree_hash(n16)}


def test_other_seed_gives_other_tickets():
    assert [t.text() for t in _plan(16, 1).tickets] != [t.text() for t in _plan(16, 2).tickets]


def test_first_tickets_do_not_depend_on_n():
    short, long = _plan(16), _plan(32)
    assert [t.text() for t in short.tickets] == [t.text() for t in long.tickets[:16]]


def test_every_block_has_the_backlog_mix():
    tickets = _plan(48).tickets
    blocks = [collections.Counter(t.kind for t in tickets[i:i + 16]) for i in range(0, 48, 16)]
    assert blocks == [collections.Counter(MIX)] * 3


def test_block_mix_matches_the_harness():
    assert MIX == L.MIX


def test_n_must_be_a_multiple_of_16():
    with pytest.raises(ValueError):
        _plan(20)


def test_layout_and_lints_are_clean(n16):
    got = (backlog_validate.layout_problems(n16), backlog_lint.lint_l1(n16), backlog_lint.lint_l2(n16),
           backlog_lint.cross_coverage(n16))
    assert got == ([], [], [], [])


def test_one_director_rule_per_block(n16):
    required = tomllib.loads((n16 / "director.toml").read_text())["required"]
    assert [(r["ticket"], r["rule"]) for r in required] == [("T01", "R2")]


def test_agent_never_gets_hidden_files(n16, tmp_path):
    staged = L.stage_agent_repo(n16, tmp_path / "work")
    names = {p.name for p in staged.rglob("*")}
    assert not names & {"features.toml", "director.toml", "scale.toml", "hidden", "reference"}


def test_three_digit_ticket_ids(tmp_path):
    (tmp_path / "tickets").mkdir()
    for k in range(1, 101):
        (tmp_path / "tickets" / f"T{k:02d}.md").write_text("- R1: x\n")
    assert (L.ticket_ids(tmp_path)[-1], L.tnum("T100")) == ("T100", 100)


def _grader():
    spec = importlib.util.spec_from_file_location("scale_test_grade", L.SHARED_GRADER)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_generated_code_agrees_with_the_oracle(n16, tmp_path):
    """The last reference passes every test of the final suite, whose values came from the oracle."""
    grade = _grader()
    spec = L.stage_suite_spec(n16, "T16", L.features_upto(n16, "T16"), tmp_path / "spec")
    passed, log = grade.run_hidden(n16 / "reference" / "T16", spec / "hidden", 300)
    expected = len(grade.inventory(spec / "hidden"))
    assert (len(passed), sorted(t for t, ok in passed.items() if not ok)) == (expected, []), log


def test_seed_fails_a_later_ticket(n16, tmp_path):
    """The seed repo fails T01's own tests, so the suites can tell work from no work."""
    grade = _grader()
    spec = L.stage_suite_spec(n16, "T01", ["T01"], tmp_path / "spec")
    passed, _ = grade.run_hidden(n16 / "repo", spec / "hidden", 300)
    t01 = [t for t, ok in passed.items() if "test_t01.py" in t]
    assert t01 and not all(passed[t] for t in t01)
