"""Unit tests for run_h20.py's pure parts (no hidden suite runs)."""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))

import run_h20 as r  # noqa: E402
from grade import load_map  # noqa: E402

TOY = {"features": {
    "F1": {"depends": [], "modules": ["p/a.py"]},
    "F2": {"depends": ["F1"], "modules": ["p/b.py"]},
    "F3": {"depends": ["F2"], "modules": ["p/c.py"]},
    "F4": {"depends": [], "modules": ["p/d.py", "p/a.py"]},
    "F5": {"depends": ["F4"], "modules": ["p/e.py"]},
}}


def test_closure_is_transitive():
    assert r.closure(TOY, "F3") == {"F1", "F2"}


def test_dependents_are_transitive():
    assert r.dependents(TOY, "F1") == {"F2", "F3"}


def test_owners_share_module():
    assert r.owners(TOY, "p/a.py") == {"F1", "F4"}


def test_valid_changes_exclude_owners_and_closure():
    assert r.valid_changes(TOY, {"F2"}) == ["F1", "F4", "F5"]


def test_valid_changes_exclude_feature_whose_closure_holds_seed():
    assert "F3" not in r.valid_changes(TOY, {"F2"})


def test_oracle_nesting():
    feats = r.oracle_features(TOY, "F1", "p/e.py")
    assert feats["A"] <= feats["Bp"] <= feats["Bpp"] and feats["Bp"] <= feats["B"]


def test_b_adds_coowner_and_seed_owner():
    assert r.oracle_features(TOY, "F1", "p/e.py")["B"] == {"F1", "F2", "F3", "F4", "F5"}


def test_bp_ignores_touched_modules():
    assert r.oracle_features(TOY, "F1", "p/e.py")["Bp"] == {"F1", "F2", "F3"}


def test_apply_mutation_not_removal():
    assert r.apply_mutation("x = not y\n", 1, 4, "not", "") == "x = y\n"


def test_apply_mutation_checks_position():
    try:
        r.apply_mutation("x = 1\n", 1, 0, "==", "!=")
    except ValueError:
        return
    raise AssertionError("expected ValueError")


def test_select_tests_acceptance_only():
    tests = [{"id": "a", "features": ["F1"], "regress": False},
             {"id": "b", "features": ["F1"], "regress": True},
             {"id": "c", "features": ["F2"], "regress": False}]
    assert r.select_tests(tests, {"F1"}) == ["a"]


def test_select_tests_c_is_everything():
    tests = [{"id": "a", "features": ["F1"], "regress": False}, {"id": "b", "features": ["F1"], "regress": True}]
    assert r.select_tests(tests, None) == ["a", "b"]


def test_run_selected_records_reference_passes(tmp_path):
    spec = r.BUILD / "libloan"
    r.build_reference(spec, tmp_path / "ref")
    ids = [t["id"] for t in r.inventory(spec / "hidden")][:3]
    out = r.run_selected(tmp_path / "ref", spec / "hidden", ids, 60)
    assert out["failed"] == [] and out["missing"] == []


def test_real_pairs_are_deterministic_and_valid():
    for name in r.SPECS:
        spec = r.BUILD / name
        fmap = load_map(spec)
        first, _ = r.choose_pairs(spec, fmap)
        second, _ = r.choose_pairs(spec, fmap)
        assert first == second and len(first) == r.N_SEEDS
        for p in first:
            src = (spec / "reference" / p["module"]).read_text(encoding="utf-8")
            new = r.apply_mutation(src, p["line"], p["col"], p["original"], p["replacement"])
            assert r.one_line_diff(src, new)
            assert p["fk"] not in p["fj"] and not set(p["fj"]) & r.closure(fmap, p["fk"])
