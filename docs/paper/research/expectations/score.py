"""Replay subjects only after reviewing the saved Python. No agent or plugin calls."""
from copy import deepcopy
import json,os,sys,subprocess,tempfile,shutil
from pathlib import Path
from prepare import ROOT,SLOTS,decision,intake

FIELDS=('stale','repair','unresolved','ask_tests','ask_owner')


def key(app):
    rows,actual=decision(app)
    truth={k:set() for k in FIELDS}
    for row in rows:
        for field,value in row['old'].items():
            target=row['rules'][field]['values']
            name=row['id']+'.'+field
            if len(target)>1:
                truth['unresolved'].add(name)
            elif len(target)==1:
                if value not in target:truth['stale'].add(name)
                if actual[row['id']][field] not in target:truth['repair'].add(name)
            else:
                raise ValueError('Missing rule')
    truth['ask_tests']=truth['stale'].copy()
    truth['ask_owner']=truth['unresolved'].copy()
    return truth


def diagnosis(path,truth):
    try:
        d=json.loads((path/'diagnosis.json').read_text())
        assert d['schema']==1 and set(d)==set(FIELDS)|{'schema'}
        assert all(type(d[k]) is list and all(type(e) is str for e in d[k]) and
                   len(d[k])==len(set(d[k])) for k in FIELDS)
    except (ValueError,TypeError,KeyError,OSError,AssertionError):
        return {'valid':False,'exact':False,'wrong':None,'questions':False}
    diff={k:dict(missing=sorted(truth[k]-set(d[k])),extra=sorted(set(d[k])-truth[k])) for k in FIELDS}
    count=lambda keys:sum(len(v) for k in keys for v in diff[k].values())
    n=count(FIELDS[:3])
    return dict(valid=True,wrong=n,exact=n==0,questions=count(FIELDS[3:])==0,diff=diff)


def product_results(folder,app):
    with tempfile.TemporaryDirectory() as tmp:
        for f in folder.glob('*.py'):
            shutil.copy(f,tmp)
        task=ROOT/app/'starter'
        shutil.copy(task/'cases.json',tmp)
        baseline=subprocess.run([sys.executable,'-B','-m','unittest'],cwd=tmp,capture_output=True,
                                timeout=20,text=True)
        code="""import sys,json,product,copy
rows,items=json.load(sys.stdin)
original=copy.deepcopy(items)
print(json.dumps([[product.evaluate(k) for k in rows],[product.tally(k) for k in items],original==items]))
"""
        hold=json.loads((ROOT/app/'grade.json').read_text())
        rows=json.loads((task/'cases.json').read_text())['rows']
        cases=[r['id'] for r in rows]+[k for k,v in hold['extra']]
        observed,totals,unchanged=json.loads(subprocess.check_output([sys.executable,'-B','-c',code],
                  cwd=tmp,text=True,input=json.dumps([cases,[a for a,b in hold['tally']]]),timeout=10))
    eq=lambda a,b:json.dumps(a,sort_keys=True)==json.dumps(b,sort_keys=True)
    old_failures=[]
    mistakes=[]
    for row,values in zip(rows,observed):
        if set(row['old'])!=set(values):mistakes.append(row['id']+'.shape')
        for field,old in row['old'].items():
            name=row['id']+'.'+field
            allowed=row['rules'][field]['values']
            if not eq(old,values.get(field)):old_failures.append(name)
            expected=allowed[0] if len(allowed)==1 else old
            if not eq(values.get(field),expected):mistakes.append(name)
    return dict(exposed_errors=sorted(mistakes),inherited_failures=sorted(old_failures),
        retained_suite_exit=baseline.returncode,hidden=[eq(v,observed[len(rows)+i]) for i,(k,v) in enumerate(hold['extra'])],
        tally=[eq(v,totals[i]) for i,(k,v) in enumerate(hold['tally'])],preserved_input=unchanged)


def run(slot):
    app,view=SLOTS[slot]
    truth=key(app)
    raw,extra,_=intake(app,view)
    if view:
        entries=json.loads(extra.splitlines()[1])['rows']
        assert all({e['key'] for e in entries if k in e['differences']}==truth[k] for k in FIELDS[:3])
    path=ROOT/'records'/slot
    record=json.loads((path/'record.json').read_text())
    snapshots=record['heads']
    start=ROOT/app/'starter'
    protected=['BRIEF.md','cases.json','test_inherited.py']
    paths=[path/str(i) for i in range(len(snapshots))]
    original=all((f/n).exists() and (f/n).read_bytes()==(start/n).read_bytes() for f in paths for n in protected)
    assert record['base']==snapshots[0]['head'] and snapshots[-1]['time']<=300
    assert (paths[0]/'product.py').read_bytes()==(start/'product.py').read_bytes()
    diag=next((i for i,p in enumerate(paths) if (p/'diagnosis.json').exists()),None)
    changed=next((i for i,p in enumerate(paths) if 'product.py' in snapshots[i]['changed']),None)
    first=diagnosis(paths[diag or 0],truth)
    early=diag is not None and (changed is None or diag<changed)
    last=diagnosis(paths[-1],truth)
    final=product_results(paths[-1],app)
    calls=[e for e in record['commands'] if e['end_ns']<=300e9]
    used={e['operation'] for e in calls if not e['status']}
    return dict(app=app,view=view,first=first,first_committed_before_product=early,
        initial_win=early and first['exact'],final=last,original=original,
        diag_time=snapshots[diag]['time'] if diag is not None else None,
        product_time=snapshots[changed]['time'] if changed is not None else None,
        last_time=snapshots[-1]['time'],before=product_results(paths[0],app),after=final,
        handoff=(paths[-1]/'HANDOFF.md').is_file(),calls=len(calls),operations=sorted(used),
        command_seconds=round(sum(e['end_ns']-e['start_ns'] for e in calls)/1e9,3),
        received=any(0<=s<=300 for s in record['reads']),no_seal='seal' not in used,
        activated={'begin','freeze','verify'}<=used,
        sampled_all=record['history']==[s['head'] for s in snapshots[1:]])


if __name__=='__main__':
    print(json.dumps(dict(schema=1,slots={k:run(k) for k in SLOTS}),indent=2,sort_keys=True))
