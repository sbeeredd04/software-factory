"""Descriptive sensitivity analysis after protocol lock. No worker scores change."""
from itertools import combinations
from pathlib import Path
import json

FIELDS=('run','operation','revision','attempt')
ROOT=Path(__file__).resolve().parent/'design'

def result(job,rows,keep):
    exits={r['exit'] for r in rows if all(r[f]==job[f] for f in keep)}
    if len(exits)>1:
        return 'conflict'
    if not exits:
        return 'pending'
    return 'passed' if exits=={0} else 'failed'

def compare():
    out={}
    for size in range(5):
        for drop in combinations(FIELDS,size):
            keep=tuple(f for f in FIELDS if f not in drop)
            changes=[]
            count=0
            for project in ('kiln','loom'):
                cases=json.loads((ROOT/(project+'.json')).read_text())
                key=json.loads((ROOT/(project+'-key.json')).read_text())
                for case in cases:
                    for job in case['jobs']:
                        name=case['ticket']+'/'+job['job']
                        count+=1
                        reference=key[name]
                        assert reference==result(job,case['receipts'],FIELDS)
                        proposed=result(job,case['receipts'],keep)
                        if proposed==reference:
                            continue
                        assert proposed!='pending'
                        if proposed in ('passed','failed'):
                            assert reference=='pending'
                            effect='unwarranted_terminal'
                        elif reference=='pending':
                            effect='unsupported_conflict'
                        else:
                            effect='unnecessary_hold'
                        changes.append(dict(project=project,job=name,expected=reference,actual=proposed,effect=effect))
            assert count==24
            counts={kind:sum(r['effect']==kind for r in changes)
                    for kind in ('unwarranted_terminal','unsupported_conflict','unnecessary_hold')}
            out[','.join(drop) or 'none']=dict(changed=len(changes),changes=changes,**counts)
    return dict(schema=1,requests=count,omitted=out)

if __name__=='__main__':
    print(json.dumps(compare(),indent=2,sort_keys=True))
