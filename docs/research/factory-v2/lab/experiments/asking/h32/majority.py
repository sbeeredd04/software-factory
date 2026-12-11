import json, sys
from collections import Counter
files, out = sys.argv[1:4], sys.argv[4]
runs = [{json.loads(l)['id']: json.loads(l) for l in open(f)} for f in files]
with open(out, 'w') as f:
    for k in runs[0]:
        c = Counter(r for run in runs for r in run[k]['asked'])
        f.write(json.dumps({'id': k, 'asked': sorted(r for r, n in c.items() if n >= 2), 'ok': all(run[k]['ok'] for run in runs), 'cost': sum(run[k]['cost'] or 0 for run in runs)}) + '\n')
