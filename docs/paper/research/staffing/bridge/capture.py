"""Capture committed products and reconcile submitted decisions in disposable checkouts."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import json
import os
import subprocess
import sys
import time

from lease import apply
from prepare import save

def read(path):
    return json.loads(path.read_bytes())

def unique(pairs):
    out = {}
    for key, value in pairs:
        if key in out:
            raise ValueError("duplicate key")
        out[key]=value
    return out

def capture(job, dest):
    repo=job/'repo'
    env=dict(PATH=os.environ['PATH'],HOME=str(job),GIT_CONFIG_NOSYSTEM='1',PYTHONDONTWRITEBYTECODE='1')
    def git(*args):
        return subprocess.check_output(['git','--literal-pathspecs',*args],cwd=repo,env=env)
    start=time.monotonic_ns()
    dest.mkdir()
    clock=read(job/'clock.json')
    commands=[json.loads(r) for r in (job/'commands.jsonl').read_text().splitlines()]
    final=git('rev-parse','HEAD').decode().strip()
    setup=read(job/'setup.json')
    events=[(c['end'],c['after']) for c in commands if c['stage'] in ('commit','offer') and c['after']]
    events.extend((h['time'],h['head']) for h in clock['heads'])
    revisions=list(dict.fromkeys([setup['base'],*(sha for _,sha in sorted(events)),final]))
    names={'TASK.md','cases.json','catalog.txt','test_base.py','test_decisions.py','decisions.json'}
    for rev in revisions:
        snap=dest/rev
        snap.mkdir()
        available=git('ls-tree','--name-only',rev).decode().splitlines()
        for f in names.intersection(available):
            (snap/f).write_bytes(git('show',rev+':'+f))
        unexpected={p for p in available if p not in names and not p.startswith('.')}
        if unexpected:
            raise ValueError('unexpected product files '+repr(unexpected))
    clean=not git('status','--porcelain','--',*sorted(names))
    record=dict(schema=1,base=setup['base'],final=final,clean=clean,clock=clock,commands=commands,
                revisions=revisions,setup=setup,epoch_ns=int((job/'epoch').read_text().split()[0]),
                dispatch=read(job/'dispatch.json'))
    save(dest/'record.json',record)
    save(dest/'recovery.json',read(job/'recovery.json'))
    assert clock['ended']=='finished' and clock['heads'][-1]['head']==final and clean
    rows=read(dest/setup['base']/'cases.json')
    def decisions():
        try:
            decoded=json.loads((dest/final/'decisions.json').read_bytes(),object_pairs_hook=unique)
            return decoded if type(decoded) is dict else {}
        except (OSError, ValueError):
            return {}
    answers=decisions()
    def record_result(row):
        label=row['ticket']
        selected=answers.get(label)
        return apply(job/label,job/'workflow',row,selected if type(selected) is dict else {})
    point=time.monotonic_ns()
    with ThreadPoolExecutor(max_workers=6) as pool:
        effects=list(pool.map(record_result,rows))
    save(dest/'effects.json',effects)
    after=time.monotonic_ns()
    response=json.loads(subprocess.check_output([str(job/'workflow/bin/factory'),'improve','--brief'],
                        cwd=repo,env=env))
    assert response['read_only']
    save(dest/'followup.json',dict(schema=1,capture_s=(point-start)/1e9,apply_s=(after-point)/1e9,
         retrospective_s=(time.monotonic_ns()-after)/1e9,runs=response['runs_examined'],
         recommendations=len(response['recommendations'])))
    print(job.name,'captured',len(revisions),'revisions',flush=True)

if __name__=='__main__':
    live, output=[Path(s).resolve() for s in sys.argv[1:3]]
    output.mkdir(exist_ok=True)
    for name in sys.argv[3:]:
        capture(live/name,output/name)
