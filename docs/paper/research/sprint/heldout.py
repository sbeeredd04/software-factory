"""Offline read mix on a separate 57-entry map with a character class and a missing owner."""
import hashlib, itertools, json, os, statistics, subprocess, sys, tempfile, time
from pathlib import Path

old, new, helper = [Path(x).resolve() for x in sys.argv[1:]]
old, new = [p / 'plugins/factory/bin/sstack' for p in (old,new)]
native = helper.parent / 'target/release/probe'
env = dict(os.environ, FACTORY_NOW='2026-01-01T00:00:00Z', PYTHONDONTWRITEBYTECODE='1',
           PROBE_PYTHON=sys.executable, PROBE_FACTORY=str(new), GIT_CONFIG_GLOBAL=os.devnull,
           GIT_CONFIG_NOSYSTEM='1')
actions = [('feature','show','s2'), ('feature','parallel'), ('feature','affected','--file','src/a.py'),
           ('next',), ('improve','--brief'), ('status',)]
def run(args,data=None):
    return subprocess.run(args,cwd=root,env=env,capture_output=True,timeout=30,input=data)
def local(exe,action,data=None):
    result=run([exe,'--project',root,*action],data)
    assert result.returncode==0, (action,result.stdout[:150],result.stderr[:100])
    return result.stdout
with tempfile.TemporaryDirectory() as folder, Path('heldout.jsonl').open('x') as out:
    root = Path(folder)
    for args in [('init','-b','main'),('config','user.name','Local Fixture'),('config','user.email','local@example.invalid'),
                 ('commit','--allow-empty','-qm','Empty fixture')]:
        assert run(['git',*args]).returncode==0
    local(new,['setup','--portable'])
    local(new,['setup','--portable','--commit'])
    rows=[dict(id='s'+str(i),title='Part '+str(i),files=[f'src/unit-{i}'],reads=[f'key-{i%9}']) for i in range(57)]
    rows[1]['files']=['src/[a-f].py']
    rows[2]['files']=['src/a.py']
    rows[3]={'id':'s3','title':'Unmapped'}
    local(new,['feature','add-many'],json.dumps(rows).encode())
    first=local(new,actions[1])
    assert json.loads(first)['unmapped']==['s3']
    for a,status in zip(actions[:2],(0,77)):
        assert run([native,'--project',root,*a]).returncode==status
    expected=None
    for block,order in enumerate(itertools.permutations(['old','new','mixed'])):
        for arm in order:
            start=time.perf_counter()
            obs=[]
            for i,a in enumerate(actions):
                cmd=old if arm=='old' else (helper if arm=='mixed' and i<2 else new)
                obs.append(hashlib.sha256(local(cmd,a)).hexdigest())
            ms=(time.perf_counter()-start)*1000
            if expected is None:expected=obs
            assert obs==expected,(arm,a,[i for i in range(len(obs)) if obs[i]!=expected[i]])
            print(json.dumps(dict(block=block,arm=arm,ms=ms,outputs=obs)),file=out,flush=True)
