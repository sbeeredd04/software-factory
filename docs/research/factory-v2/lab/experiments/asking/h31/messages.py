import json, random, sys
from pathlib import Path
R = Path(sys.argv[1]); out = Path(sys.argv[2])
key = [json.loads(l) for l in open(out / 'key.jsonl')]
msgs = {}
for k in key:
    t = (k['stamp'], k['arm'], k['task'], k['level'], k['trial'], k['round'])
    msgs.setdefault(t, set()).update(k['current_matched'])
rows = []
for (stamp, arm, task, level, trial, rnd), matched in msgs.items():
    suf = '' if rnd == 1 else f'-r{rnd-1}'
    fs = list((R / stamp).glob(f'*-{task}-{level}-{trial}-{stamp}{suf}.json'))
    assert len(fs) == 1, (stamp, task, level, trial, rnd, fs)
    f = fs[0]
    text = json.loads(f.read_text()).get('result') or ''
    rows.append(dict(stamp=stamp, arm=arm, task=task, level=level, trial=trial, round=rnd, matched=sorted(matched), text=text))
random.Random(31).shuffle(rows)
with open(out / 'messages.jsonl', 'w') as a, open(out / 'mkey.jsonl', 'w') as b:
    for i, r in enumerate(rows):
        mid = f'm{i:03d}'
        a.write(json.dumps(dict(id=mid, task=r['task'], text=r['text'])) + '\n')
        b.write(json.dumps(dict(id=mid, **{k: v for k, v in r.items() if k != 'text'})) + '\n')
print(len(rows))
