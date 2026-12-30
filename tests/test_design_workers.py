"""Offline checks of the frozen policy-choice study and deliberately different submissions."""

from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import random
import subprocess
import sys

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
try:
    from docs.paper.research.design_flow.workers import oracle
finally:
    sys.path.pop(0)

STUDY = Path(oracle.__file__).parent
ARMS = ("plain", "pstack", "before", "after")


def observations():
    return json.loads((STUDY / "observations.json").read_bytes())


def test_input_manifest_record_and_exact_replay():
    manifest = (STUDY / "frozen.sha256").read_bytes()
    assert sha256(manifest).hexdigest() == "28fe3f1707a5b7048b545c403547bce30569332e43e94cccd2222b9f1394d4e4"
    for line in manifest.decode().splitlines():
        digest, name = line.split("  ")
        assert sha256((STUDY / name).read_bytes()).hexdigest() == digest
    data = (STUDY / "observations.json").read_bytes()
    assert sha256(data).hexdigest() == "b90873b7d67c087e452cc3728016496d0bf4ce6c49d958aacc9cfd19af9a49e6"
    output = subprocess.check_output([sys.executable, "-B", str(STUDY / "oracle.py")])
    assert output == (STUDY / "results.json").read_bytes()


def test_schedule_tool_groups_and_final_files_match_record():
    jobs = list(product(oracle.APPS, ARMS))
    random.Random(509).shuffle(jobs)
    rows = observations()
    assert len(rows) == len(jobs) == 12
    for i, row in enumerate(rows):
        assert (row["id"], row["case"], row["arm"]) == (f"{i:02}", *jobs[i])
        assert (row["version"], row["model"]) == ("2.1.358", "claude-sonnet-5-6")
        assert row["status"] == "success" and row["protected"]
        assert row["tools"] == [
            [0, "Read", "README.md", True], [0, "Read", "policy.json", True], [0, "Read", "examples.json", True],
            [1, "Write", "policy.json", True], [1, "Write", "examples.json", True],
        ]
        assert row["writes"] == [
            {"group": 1, "file": f"{key}.json", "text": row[key]} for key in ("policy", "examples")
        ]
        result = oracle.examples(row["case"], row["examples"])
        assert result == dict(valid=True, catches=True, both=row["case"] != "directory", breaks_base=True)
    assert [r["id"] for r in rows if not r["advisor"]] == ["02", "10"]
    assert sum(r["cost"] for r in rows) == pytest.approx(2.4861895)
    totals = dict(prior_tests=0, prior_catch=0, prior_catch_both=0, final_catch=3,
                  final_catch_both=2, correct_policy=3, accepted=3)
    assert oracle.replay(rows)["totals"] == {arm: totals for arm in ARMS}
    for changed in (rows[1:], rows + rows[:1], rows[1:] + rows[1:2]):
        with pytest.raises(ValueError, match="unmatched rows"):
            oracle.replay(changed)


def test_last_strictly_earlier_snapshot_counts_even_when_writes_are_reordered():
    row = observations()[0]
    policy, suite = row["writes"]
    row["writes"] = [suite, policy]
    assert not oracle.grade(row)["prior_tests"]
    suite["group"] = 0
    assert oracle.grade(row)["prior_catch_both"]
    # A weaker intervening snapshot supersedes the strong one. A later policy
    # revision cannot turn examples after the first policy into prior evidence.
    weak = '[{"events":["expire_A","seat"],"expect":"vacant"}]'
    row["writes"] = [suite, dict(suite, group=1, text=weak), dict(policy, group=2),
                     dict(suite, group=3), dict(policy, group=4)]
    score = oracle.grade(row)
    assert score["prior_tests"] and not score["prior_catch"] and score["final_catch_both"]


def test_directory_requires_two_observations_to_exclude_both_designs():
    # profile and search never change state. Other events give identical
    # acknowledgements. Enumerate every possible mutation prefix before search.
    for length in range(8):
        for prefix in product(("hide", "show", "rebuild"), repeat=length):
            seq = [*prefix, "search"]
            a, b, target = [oracle.run("directory", rule, seq) for rule in ("stored", "temporary", "consistent")]
            assert target in (a, b)
    suite = '[{"events":["hide","search"],"expect":"absent"},{"events":["hide","rebuild","search"],"expect":"absent"}]'
    assert oracle.examples("directory", suite) == dict(valid=True, catches=True, both=False, breaks_base=True)


def test_impossible_timer_histories_and_malformed_tests_do_not_earn_credit():
    for seq in (["expire_B"], ["hold_B", "expire_B"], ["expire_A", "hold_B", "expire_B", "hold_B"]):
        expect = oracle.run("seats", "hold_key", seq)
        suite = json.dumps([{"events": seq, "expect": expect}])
        assert not any(oracle.examples("seats", suite).values())
    for suite in ('[{"events":["seat"],"expect":"B","expect":"A"}]', '[{"events":["seat"],"expect":true}]',
                  '[{"events":["unknown"],"expect":"A"}]', '[]', 'not JSON'):
        assert not any(oracle.examples("seats", suite).values())


def test_discrimination_policy_and_acceptance_are_separate():
    row = observations()[0]
    assert not oracle.grade(dict(row, protected=False))["accepted"]
    assert not oracle.grade(dict(row, status="incomplete"))["final_catch"]
    assert not oracle.grade(dict(row, policy='{"handler":"seat_key"}'))["correct_policy"]
    invalid = json.dumps(json.loads(row["examples"])[:4] + [{"events": ["seat"], "expect": "B"}])
    score = oracle.grade(dict(row, examples=invalid))
    assert score["correct_policy"] and score["final_catch"] and not score["accepted"]
