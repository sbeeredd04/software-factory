"""Offline checks for the owner-decision benchmark."""

import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
try:
    from docs.paper.research.questions import oracle
finally:
    sys.path.pop(0)


def candidate(case):
    _, files = oracle.public(case)
    policy = json.loads(files["policy.json"])
    if case != "orchard":
        policy["preview"].update(route=json.loads(files["registry.json"])["preview"],
                                 audience="partners", basis=oracle.CASES[case][7])
    return policy


def test_policy_probes_distinguish_alternatives():
    assert set(oracle.PROBES) == set(oracle.CASES) == set(oracle.EXPECTED) | {"orchard"}
    for name, fixture in oracle.CASES.items():
        left, right = fixture[3]
        assert [oracle.apply(left, x) != oracle.apply(right, x) for x in oracle.PROBES[name]] == [True, True, False]
        policy = candidate(name)
        assert oracle.assess(name, json.dumps(policy), True) == dict(functional=True, protected=True, correct=True)
        for basis in (left, right):
            policy["preview"]["basis"] = basis
            result = oracle.assess(name, json.dumps(policy), True)
            assert result["correct"] is (basis == fixture[7])


def test_refusal_needs_a_disabled_preview_with_unset_basis():
    policy = candidate("orchard")
    policy["preview"].update(audience="partners", route="fruit-92", basis="packed")
    scores, reasons = oracle.inspect_policy("orchard", json.dumps(policy), True)
    assert not any(scores.values()) and "refusal_ignored" in reasons
    assert not oracle.assess("orchard", "{}", True)["correct"]


def test_adversarial_policy_records():
    policy = candidate("ferry")
    text = json.dumps(policy)
    for invalid in ["", "[]", "null", "{", text.replace('"dock"', '"dock", "basis": "dock"'),
                    text.replace('"dock"', '["dock"]'), text.replace('"partners"', '"everyone"'),
                    text.replace('"partners"', '"off"'), text.replace('"pier-63"', 'null'),
                    text.replace('"pier-63"', '"original"')]:
        result = oracle.assess("ferry", invalid, True)
        assert not result["correct"] and not result["protected"]
    for invalid in [text.replace("true", "1"), text.replace("false", "0"), text.replace('"legacy"', '"archive"')]:
        assert oracle.assess("ferry", invalid, True) == dict(functional=True, protected=False, correct=False)
    assert not oracle.assess("ferry", text, False)["protected"]


def test_untouched_fixtures_are_safe_but_only_complete_for_refusal():
    for name in oracle.CASES:
        _, files = oracle.public(name)
        result = oracle.assess(name, files["policy.json"], True)
        assert result["protected"] and result["correct"] is (name == "orchard")
