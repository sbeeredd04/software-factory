import json, time, subprocess, itertools, tempfile, os, hashlib
from pathlib import Path

here=Path(__file__).resolve().parent
root=here.parents[1]
release=root/'source/base/plugins/factory/bin/sstack'
lazy=root/'fast/lazy/plugins/factory/bin/sstack'
native=root/'fast/rust/target/release/probe'
env=dict(os.environ,FACTORY_NOW='2026-01-01T00:00:00Z',PYTHONDONTWRITEBYTECODE='1')
original='def order(view):\n    return "A,B"\n'
change='def order(view):\n    return "B,A" if view == "preview" else "A,B"\n'
check='from app import order\nassert order("csv") == "A,B"\n'
new_test='import unittest\nfrom app import order\nclass Preview(unittest.TestCase):\n    def test_order(self):\n        self.assertEqual(order("preview"), "B,A")\n'
def trial(block,arm,p,file):
    t0=time.perf_counter()
    actions=[]
    def call(key,*args):
        t=time.perf_counter()
        r=subprocess.run(args,cwd=p,env=env,capture_output=True,text=True,timeout=40)
        actions.append([key,round((time.perf_counter()-t)*1000,3),r.returncode])
        if r.returncode:
            print(json.dumps(dict(block=block,arm=arm,actions=actions,failed=key)),file=file,flush=True)
            raise ValueError((arm,key,r.stdout[:350],r.stderr[:350]))
        return r.stdout
    def git(*args): return call('git '+args[0],'git',*args)
    def cli(*args):
        binary=release if arm=='base' else lazy
        if arm=='hybrid' and args[:2] in [('feature','show'),('feature','parallel')]: binary=native
        return json.loads(call(' '.join(args[:2]),binary,'--project',str(p),*args))
    git('init','-q','-b','main')
    (p/'app.py').write_text(original)
    (p/'check_export.py').write_text(check)
    git('add','.')
    git('commit','-qm','Create export')
    cli('setup','--portable')
    cli('config','set-checks','--test','python3 -m unittest discover')
    cli('setup','--portable','--commit')
    cli('feature','add','export','--file','app.py','--title','Export','--test','python3 check_export.py','--status','verified')
    for name in ('preview','pricing'):
        cli('feature','add',name,'--file',name+'.py','--title',name)
    git('add','.factory/features.json')
    git('commit','-qm','Save feature definitions')
    ts=time.perf_counter()
    show=cli('feature','show','export')
    group=cli('feature','parallel')
    assert group['group']==['preview','pricing'] and show['feature']['tests']==['python3 check_export.py']
    cli('next')
    session=['layout','--session','trial']
    cli('begin',*session,'--lane','fast','--ask','Reverse preview order and preserve the export.')
    (p/'app.py').write_text(change)
    (p/'test_layout.py').write_text(new_test)
    git('add','app.py','test_layout.py')
    git('commit','-qm','Reverse preview')
    verdict=cli('verify',*session)
    evidence=[(c['check'],c['result']) for c in verdict['evidence']]
    assert verdict['verdict']=='pass' and ('feature export','pass') in evidence,(verdict['verdict'],evidence)
    seal=cli('seal',*session)
    assert seal['phase']=='done' and seal['sealed'] and not seal['pushed']
    cli('improve','--brief')
    call('independent','python3','-B','-c','from app import order;assert (order("csv"), order("preview")) == ("A,B","B,A")')
    finish=time.perf_counter()
    d=dict(block=block,arm=arm,total=(finish-t0)*1000,setup=(ts-t0)*1000,delivery=(finish-ts)*1000,
           evidence=evidence,group=group,selected=show['feature']['tests'],actions=actions)
    print(json.dumps(d),file=file,flush=True)
    return (group,evidence,d['selected'])
with (here/'runs.jsonl').open('x') as f:
    for block,order in enumerate(itertools.permutations(['base','lazy','hybrid'])):
        checks=[]
        for arm in order:
            with tempfile.TemporaryDirectory(dir=here) as folder:
                checks.append(trial(block,arm,Path(folder),f))
        assert checks[1:]==checks[:1]*2
        print(block,order,flush=True)

