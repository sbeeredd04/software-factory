"""Run once from the study directory. Arguments are two repository roots and the experimental native wrapper."""
from pathlib import Path
import hashlib, itertools, json, os, subprocess, sys, tempfile, time

baseline, candidate, wrapper = map(lambda s: Path(s).resolve(), sys.argv[1:])
records = [{"id": "listing", "title": "Public listing", "status": "verified", "files": ["catalog.py"],
            "writes": ["catalog"], "tests": ["python3 -B protected.py"]}]
for i in range(203):
    row = {"id": f"section-{i:03}", "title": f"Section {i}", "files": [f"sections/{i}.py"],
           "writes": [f"feed{i}"], "reads": [f"feed{i-1}"] if i and i%4 else []}
    if i%13==0:
        row["files"].append("shared/format.py")
    if i%61==0:
        row["status"]="in_progress"
    records.append(row)
env=dict(os.environ, FACTORY_NOW="2026-01-01T00:00:00Z", PYTHONDONTWRITEBYTECODE="1",
         GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull, GIT_AUTHOR_DATE="2026-01-01T00:00:00Z",
         GIT_COMMITTER_DATE="2026-01-01T00:00:00Z", PROBE_PYTHON=sys.executable,
         PROBE_FACTORY=str(candidate/"plugins/factory/bin/sstack"))
def digest(b):
    return hashlib.sha256(b).hexdigest()
def one(arm, block, root, out):
    start=time.perf_counter()
    log={}
    def call(args,stdin=None):
        run=subprocess.run(args,input=stdin,capture_output=True,cwd=root,env=env,timeout=45)
        if run.returncode:
            raise RuntimeError((arm,block,args[:3],run.returncode,run.stdout[:220],run.stderr[:170]))
        return run.stdout
    def git(*cmd): call(['git',*cmd])
    def command(*args,stdin=None):
        native=arm=='mixed' and args[:2] in (('feature','show'),('feature','parallel'))
        entry=[wrapper] if native else [sys.executable,'-B',(baseline if arm=='before' else candidate)/'plugins/factory/bin/sstack']
        t=time.perf_counter()
        value=json.loads(call([*entry,'--project',str(root),*args],stdin))
        name=' '.join(args[:2]) if args[0]=='feature' else args[0]
        log[name]=log.get(name,0)+(time.perf_counter()-t)*1000
        return value
    git('init','-q','-b','main')
    git('config','user.name','Local test')
    git('config','user.email','local@example.invalid')
    (root/'catalog.py').write_text('def price(cents, wholesale=False):\n    return cents\n')
    (root/'protected.py').write_text('from catalog import price\nassert price(399)==399\n')
    git('add','.')
    git('commit','-qm','Start catalog')
    command('setup','--portable')
    command('config','set-checks','--test','python3 -B -m unittest discover')
    command('setup','--portable','--commit')
    start_map=time.perf_counter()
    if arm=='before':
        for row in records:
            args=['feature','add',row['id'],'--title',row['title']]
            if 'status' in row:args.extend(['--status',row['status']])
            for key,opt in [('files','--file'),('reads','--reads'),('writes','--writes'),('tests','--test')]:
                for value in row.get(key,[]):args.extend([opt,value])
            command(*args)
    else:
        data=json.dumps(records).encode()
        ids=command('feature','add-many','--preview',stdin=data)['ids']
        assert command('feature','add-many',stdin=data)['added']==ids==[r['id'] for r in records]
    end_map=time.perf_counter()
    map_hash=digest((root/'.factory/features.json').read_bytes())
    git('add','.factory/features.json')
    git('commit','-qm','Map the catalog')
    ready=time.perf_counter()
    item=command('feature','show','listing')
    group=command('feature','parallel')
    assert item['feature']['tests']==['python3 -B protected.py'] and group['group'] and group['conflicts']
    command('next')
    who=['price','--session','trial']
    command('begin',*who,'--lane','fast','--ask','Give wholesale orders a 10 percent discount rounded down, preserving public cents.')
    (root/'catalog.py').write_text('def price(cents, wholesale=False):\n    return cents * 9 // 10 if wholesale else cents\n')
    (root/'test_catalog.py').write_text('import unittest\nfrom catalog import price\nclass Wholesale(unittest.TestCase):\n    def test_rounding(self):\n        self.assertEqual(price(399,True),359)\n')
    git('add','catalog.py','test_catalog.py')
    git('commit','-qm','Apply wholesale discount')
    v=command('verify',*who,'--whole-suite')
    checks=[[e['check'],e['result']] for e in v['evidence']]
    assert v['verdict']=='pass' and ['feature listing','pass'] in checks and ['change-test','pass'] in checks, checks
    s=command('seal',*who)
    assert s['sealed'] and not s['pushed'] and s['phase']=='done'
    command('improve','--brief')
    call([sys.executable,'-B','-c','from catalog import price;assert [(price(i),price(i,True)) for i in range(500)]==[(i,i*9//10) for i in range(500)]'])
    end=time.perf_counter()
    evidence=dict(map=map_hash,read=digest(json.dumps(item,sort_keys=True).encode()),group=digest(json.dumps(group,sort_keys=True).encode()),checks=checks,phase=s['phase'])
    print(json.dumps(dict(arm=arm,block=block,inventory=(end_map-start_map)*1000,installation=(ready-start)*1000,
        delivery=(end-ready)*1000,total=(end-start)*1000,commands=log,evidence=evidence)),file=out,flush=True)
    print(block,arm,round(end_map-start_map,3),round(end-ready,3),flush=True)
    return evidence

first=None
with Path('runs.jsonl').open('x') as out:
    for block,order in enumerate(itertools.permutations(('before','after','mixed'))):
        for arm in order:
            with tempfile.TemporaryDirectory() as path:
                e=one(arm,block,Path(path),out)
                if first is None:first=e
                assert e==first
