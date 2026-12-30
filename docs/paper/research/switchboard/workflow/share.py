"""Decompose the recorded workflow, with one weighted fraction per trial."""
import json
import statistics
from pathlib import Path

here = Path(__file__).resolve().parent
rows = [json.loads(line) for line in (here / 'runs.jsonl').read_text().splitlines()]
groups = {
    'two feature reads': ['feature show', 'feature parallel'],
    'begin': ['begin layout'],
    'verify': ['verify layout'],
    'seal': ['seal layout'],
    'begin, verify and seal': ['begin layout', 'verify layout', 'seal layout'],
}
for arm in ['base', 'lazy', 'hybrid']:
    print(arm)
    runs = [r for r in rows if r['arm'] == arm]
    assert len(runs) == 6
    for label, keys in groups.items():
        per_run = [[ms for key, ms, code in r['actions'] if key in keys and code == 0] for r in runs]
        assert all(len(times) == len(keys) for times in per_run)
        duration = [sum(times) for times in per_run]
        share = [ms / r['total'] for ms, r in zip(duration, runs)]
        f = statistics.median(share)
        print(f'{label:25s} {statistics.median(duration):7.1f} ms   {f*100:5.2f}% [{min(share)*100:.2f}, {max(share)*100:.2f}]')
