"""Check finite pairs and replay the study's observed integrated snapshots."""
from itertools import product
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[3]/'scripts'))
from priority_evidence import compare


def finite():
    plan=dict(protect=['saved'],required=['apply','undo'],optional=['a','b'])
    ids=sum(plan.values(),[])
    states=[dict(zip(ids,bits)) for bits in product([True,False],repeat=len(ids))]
    total=loss=hidden=rise=unknown=0
    for old,new in product(states,repeat=2):
        b,a=dict(head='a',checks=old),dict(head='b',checks=new)
        out=compare(plan,('a','b'),b,a)
        total+=1
        lost=sorted(k for k in ids if old[k] and not new[k])
        assert out['lost']==lost
        assert out['added']==sorted(k for k in ids if new[k] and not old[k])
        assert out['required_open']==sorted(k for k in plan['required'] if not new[k])
        assert out['protected_open']==(['saved'] if not new['saved'] else [])
        if set(lost)&{'apply','undo','saved'}:
            loss+=1
            hidden+=sum(new.values())>=sum(old.values())
            rise+=sum(new.values())>sum(old.values())
        for invalid in (dict(a,head="side"),dict(a,checks=dict(new,apply=None)),
                        dict(a,checks={k:v for k,v in new.items() if k!='undo'})):
            assert compare(plan,('a','b'),b,invalid)['status']=='unknown'
            unknown+=1
    return dict(total=total,loss=loss,invisible_if_count_does_not_fall=hidden,
                invisible_even_on_strict_increase=rise,unsupported_pairs=unknown)


def observe(windows,names):
    transitions=[]
    for n,row in enumerate(windows,1):
        series=row['timeline']
        plan=dict(protect=['baseline'],required=sorted(set(series[0]['groups'])-{'baseline'}),optional=names)
        def report(s):
            checks=dict(s['groups'])
            checks.update({q:q in s['queries'] for q in names})
            return dict(head=s['head'],checks=checks)
        for i,(old,new) in enumerate(zip(series,series[1:]),1):
            out=compare(plan,(old['head'],new['head']),report(old),report(new))
            assert out['status']=='observed'
            transitions.append(dict(phase=n,step=i,seconds=new['time'],delta=out))
    return transitions


if __name__=='__main__':
    study=HERE.parent/'coil'
    data=json.loads((study/'results.json').read_text())
    names=sorted(line.split()[1] for line in (study/'starter/backlog.md').read_text().splitlines()
                 if line.startswith('### '))
    assert len(names)==len(set(names))==32
    observations={k:observe(v['windows'],names) for k,v in data['arms'].items()}
    print(json.dumps(dict(schema=1,pairs=finite(),samples=observations),sort_keys=True,indent=2))
