import json, sys
from pathlib import Path
d = Path(sys.argv[1])
a = {json.loads(l)['id']: set(json.loads(l)['asked']) for l in open(d / 'labels.jsonl')}
b = {json.loads(l)['id']: set(json.loads(l)['asked']) for l in open(d / 'labels2.jsonl')}
assert a.keys() == b.keys()
both = sum(len(a[m] & b[m]) for m in a); onlya = sum(len(a[m] - b[m]) for m in a); onlyb = sum(len(b[m] - a[m]) for m in a)
exact = sum(a[m] == b[m] for m in a)
print('messages', len(a), 'identical label sets', exact, 'pairs both', both, 'only1', onlya, 'only2', onlyb, 'jaccard', round(both / (both + onlya + onlyb), 3))
for name, fn in [('intersection', lambda m: a[m] & b[m]), ('union', lambda m: a[m] | b[m]), ('second', lambda m: b[m])]:
    with open(d / f'labels_{name}.jsonl', 'w') as f:
        for m in a: f.write(json.dumps({'id': m, 'asked': sorted(fn(m))}) + '\n')
