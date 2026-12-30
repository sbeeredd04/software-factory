from pathlib import Path
from statistics import median
from itertools import permutations
import json
d = Path(__file__).resolve().parent
rows = list(map(json.loads, (d/'runs.jsonl').read_text().splitlines()))
arms = ('base','lazy','hybrid')
assert len(rows) == 18 and len({(r['block'], r['arm']) for r in rows}) == 18
for i, order in enumerate(permutations(arms)):
    assert tuple(r['arm'] for r in rows if r['block']==i)==order
for row in rows:
    assert all(code==0 for _,_,code in row['actions'])
    for field in ['selected','group','evidence']:
        assert row[field] == rows[0][field]
    assert ['feature export','pass'] in row['evidence']
for metric in ['setup','delivery','total']:
    print(metric,'ms')
    values = {a:[r[metric] for r in rows if r['arm']==a] for a in arms}
    for arm, vs in values.items():
        print(arm, 'median', round(median(vs),2), 'worst', round(max(vs),2))
    for a,b in zip(arms,arms[1:]):
        delta=[v-w for v,w in zip(values[a],values[b])]
        print('from',a,'to',b,'faster',sum(v>0 for v in delta),'paired saving ms',round(median(delta),2),
              'paired percent', round(100*median(s/v for s,v in zip(delta,values[a])),2))
print('Each arm',len(rows[0]['actions']),'recorded subprocesses per assignment')

