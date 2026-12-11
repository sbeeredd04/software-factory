import json, sys, tomllib
from collections import defaultdict
from pathlib import Path
repo, pt = Path(sys.argv[1]), json.load(open(sys.argv[2]))
NEVER = {('bake-cancel','R07'),('bake-dozen','R04'),('bake-dozen','R05'),('bake-dozen','R06'),('lend-due','R04'),('lend-due','R08'),('lend-holds','R03'),('lend-holds','R04'),('lend-holds','R07')}
c = defaultdict(lambda: defaultdict(lambda: [0, 0]))
for t in pt:
    rec = tomllib.loads((repo / f"bench/mini/vague2/tasks/{t['task']}/record.toml").read_text())
    A = [r['id'] for r in rec['requirement'] if r['tags'].get(t['level']) == 'A']
    for rid in A:
        kind = 'never-asked' if (t['task'], rid) in NEVER else 'asked-by-someone'
        x = c[t['arm']][kind]; x[1] += 1; x[0] += rid not in t['failing']
        y = c[t['arm']][(t['task'], rid)] if kind == 'never-asked' else None
        if y is not None: y[1] += 1; y[0] += rid not in t['failing']
    # trial fails only on never-asked
    f = set(t['failing']); c[t['arm']]['fails'][1] += t['fail']
    c[t['arm']]['fails'][0] += t['fail'] and bool(f) and all((t['task'], r) in NEVER for r in f)
for arm, d in c.items():
    print(arm, 'passed/total never-asked', d['never-asked'], 'asked-by-someone', d['asked-by-someone'], 'fails explained only by never-asked', d['fails'])
    print('   ', ' '.join(f"{k[0]}:{k[1]}={v[0]}/{v[1]}" for k, v in sorted((k, v) for k, v in d.items() if isinstance(k, tuple))))
