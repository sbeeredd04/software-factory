import json, sys, tomllib
from collections import defaultdict
from pathlib import Path
repo, h31 = Path(sys.argv[1]), Path(sys.argv[2])
L = lambda f: {json.loads(l)['id']: set(json.loads(l)['asked']) for l in open(h31 / f)}
a, b = L('labels.jsonl'), L('labels2.jsonl')
keys = [json.loads(l) for l in open(h31 / 'mkey.jsonl')]
asked = defaultdict(set)
for k in keys:
    asked[(k['stamp'], k['task'], k['level'], k['trial'])] |= a[k['id']] & b[k['id']]
STAMPS = {'20261211T140407Z': 'factory', '20261211T140417Z': 'baseline', '20261211T140412Z': 'deferred', '20261211T141848Z': 'deferred-v2'}
tot = defaultdict(lambda: [0, 0])
for st, arm in STAMPS.items():
    for row in map(json.loads, open(repo / f'bench/results/{st}.jsonl')):
        if row['level'] == 'L2': continue
        rec = tomllib.loads((repo / f"bench/mini/vague2/tasks/{row['task']}/record.toml").read_text())
        A = [r['id'] for r in rec['requirement'] if r['tags'].get(row['level']) == 'A']
        got = asked.get((st, row['task'], row['level'], row['trial']), set())
        for rid in A:
            t = tot[(arm, row['task'], rid)]; t[0] += rid in got; t[1] += 1
            tt = tot[(arm, 'ALL', '')]; tt[0] += rid in got; tt[1] += 1
for arm in STAMPS.values():
    print(arm, 'ask-only reqs asked', tot[(arm, 'ALL', '')])
tasks = sorted({k[1] for k in tot if k[1] != 'ALL'})
for t in tasks:
    for rid in sorted({k[2] for k in tot if k[1] == t}):
        print(t, rid, ' '.join(f"{arm}={tot[(arm, t, rid)][0]}/{tot[(arm, t, rid)][1]}" for arm in STAMPS.values()))
