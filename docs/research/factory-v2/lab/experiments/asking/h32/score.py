import json, os, sys
from pathlib import Path
h31, outf = Path(sys.argv[1]), sys.argv[2]
gold = {json.loads(l)['id']: set(json.loads(l)['asked']) for l in open(h31 / 'labels_intersection.jsonl')}
keys = {json.loads(l)['id']: json.loads(l) for l in open(h31 / 'mkey.jsonl')}
res = [json.loads(l) for l in open(outf)]
print('ok', sum(r['ok'] for r in res), '/', len(res), 'cost', round(sum(r['cost'] or 0 for r in res), 4))
for arm in ['all'] + sorted({keys[r['id']]['arm'] for r in res}):
    tp = fn = fp = 0
    for r in res:
        if arm != 'all' and keys[r['id']]['arm'] != arm: continue
        got, g = set(r['asked']), gold[r['id']]
        tp += len(got & g); fn += len(g - got); fp += len(got - g)
    print(f'{arm:12} tp={tp} fn={fn} fp={fp} recall={round(tp/(tp+fn),3) if tp+fn else None} precision={round(tp/(tp+fp),3) if tp+fp else None}')
if len(sys.argv) > 3:
    for r in res:
        got, g = set(r['asked']), gold[r['id']]
        if got != g: print(r['id'], keys[r['id']]['arm'], keys[r['id']]['task'], 'judge', sorted(got), 'gold', sorted(g))
