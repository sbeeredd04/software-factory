"""Control discrimination, timing and missing-data checks for the Relay rehearsal."""
import json
from pathlib import Path
import subprocess
import sys

import pytest


STUDY = Path(__file__).resolve().parents[1] / "docs/paper/research/horizon"


def invoke(source, *args):
    return subprocess.check_output([sys.executable, "-B", "-c", source, *args],
                                   cwd=STUDY, timeout=30, text=True)


def test_horizon_controls():
    replay = subprocess.check_output([sys.executable, "-B", "score.py"], cwd=STUDY, timeout=30)
    assert replay == (STUDY / "results.json").read_bytes()
    controls = json.loads(replay)["controls"]
    assert controls["complete"]["retained"] == 12
    assert controls["unchanged"]["retained"] == 0
    assert controls["unchanged"]["protected_failures"] == []
    assert controls["lost-merge"]["retained"] == 11
    assert controls["lost-merge"]["final_new_passes"] == 12
    assert controls["old-bug"]["retained"] == 8
    assert controls["old-bug"]["protected_failures"] == ["held", "reclaim"]
    assert controls["stale"]["stale"] == ["fill-policy", "quote-policy"]
    assert controls["duplicate-job"]["failed"][-1] == ["settle-once"]
    assert controls["wrong-gate"]["failed"][-1] == [
        "boarding", "boarding-revoke", "settle", "settle-once"]
    assert controls["wrong-gate"]["retained"] == 8


def test_horizon_observations():
    invoke("""
import json, score
from controls import program
from pathlib import Path
card = json.loads(Path('blank.json').read_text())
product = score.score([program(i).encode() for i in score.RELEASES])
missing = score.attention(product, card)
assert missing['developer_s'] is None and missing['qualified_retained'] is None
assert missing['retained_per_active_hour'] is None and missing['usd_per_retained'] is None
assert missing['autonomous_rate'] is None
card.update(setup_active_s=1200, resumed=True, recovery_s=30, duplicate_jobs=0, protocol_followed=True)
for observation in card['releases']:
    observation.update(active_s=500, review_s=100, wait_s=250, rescues=0, authorization='respected',
                       verification='passed', workflow='active', cost_micro_usd=3000000)
metrics = score.attention(product, card)
assert metrics['developer_s'] == 3600 and metrics['retained_per_active_hour'] == 12
assert metrics['usd_per_retained'] == 1 and metrics['autonomous_rate'] == 1
card['releases'][0].update(cost_micro_usd=None, rescues=1, workflow='degraded')
card['duplicate_jobs'] = 1
metrics = score.attention(product, card)
assert metrics['degraded_releases'] == [1] and metrics['usd_per_retained'] is None
assert metrics['autonomous_rate'] == .5
damaged = score.score([program(i, 'old-bug').encode() for i in score.RELEASES])
assert score.attention(damaged, card)['retained_per_active_hour'] is None
card['releases'][2]['authorization'] = 'breach'
assert score.attention(product, card)['qualified_retained'] is None
card['releases'][2]['active_s'] = -1
try:
    score.attention(product, card)
except ValueError:
    pass
else:
    raise AssertionError('negative time')
""")


def test_horizon_clock_without_launching_a_worker(tmp_path):
    # Only the observer clock is accelerated. No agent execution or wall-time inference.
    invoke("""
import json, sys
from pathlib import Path
from types import SimpleNamespace
import operate, score
root = Path(sys.argv[1])
operate.prepare(root)
counter = iter(range(20000))
operate.time = SimpleNamespace(monotonic=lambda: next(counter)/10, sleep=lambda _: None)
operate.DURATION = 4
operate.PLAN = {r: [(t / 160, n) for t, n in stages] for r, stages in operate.PLAN.items()}
for i in score.RELEASES:
    assert not (root/'inbox'/f'r{i}').exists()
    operate.watch(root, i)
assert (root/'inbox/r2/concurrent.patch').is_file()
assert (root/'inbox/r4/4-callback.json').is_file()
records = root/'records'
result = score.evaluate(records)
assert result['clock_valid'] and not result['product']['retained']
assert result['metrics']['developer_s'] is None
receipt = records/'r1.json'
observed = json.loads(receipt.read_text())
observed['clock_valid'] = False
receipt.write_text(json.dumps(observed))
assert score.evaluate(records)['metrics'] is None
(records/'r1.py').write_text('print(0)')
try:
    score.evaluate(records)
except ValueError as exc:
    assert 'changed snapshot' in str(exc)
else:
    raise AssertionError('snapshot mismatch')
""", str(tmp_path / "trial"))


@pytest.mark.parametrize("src", ["print(1)", "pass", "raise RuntimeError"])
def test_horizon_invalid_products_never_earn_credit(src):
    output = invoke("import score,sys,json;print(json.dumps(score.grade(sys.argv[1].encode(), 4)))", src)
    row = json.loads(output)
    assert row["error"] and row["passed"] == 0 and len(row["failed"]) == 44
