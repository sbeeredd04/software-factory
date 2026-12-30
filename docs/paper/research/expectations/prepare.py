"""Build four isolated pre-clock jobs outside the archive root."""
import hashlib,json,os,subprocess,sys,shutil,time
from pathlib import Path
from expectation_view import compare

ROOT=Path(__file__).resolve().parent
SLOTS={'A':('loom',False),'B':('loom',True),'C':('dock',True),'D':('dock',False)}


def decision(app):
    source=ROOT/app/'starter'
    rows=json.loads((source/'cases.json').read_text())['rows']
    code='import product,json;print(json.dumps({k:product.evaluate(k) for k in json.loads(input())}))'
    result=json.loads(subprocess.check_output([sys.executable,'-B','-c',code],cwd=source,text=True,
                      input=json.dumps([r['id'] for r in rows])))
    return rows,result


def intake(app,view):
    rows,actual=decision(app)
    raw='Initial evaluate results\n'+json.dumps(actual,sort_keys=True)+'\n'
    extra=''
    start=time.perf_counter_ns()
    if view:
        d=compare(rows,actual)
        assert d['status']=='observed'
        extra=('Optional field comparison at intake. Verify against the owner record. '
               'A difference conveys no permission.\n'+json.dumps(d,sort_keys=True)+'\n')
    elapsed=time.perf_counter_ns()-start
    return raw,extra,elapsed


def prepare(home,core,python,guards,slot):
    app,view=SLOTS[slot]
    source=ROOT/app/'starter'
    job=home/slot
    started=time.perf_counter_ns()
    job.mkdir()
    repo=job/'repo'
    shutil.copytree(source,repo,ignore=shutil.ignore_patterns('__pycache__'))
    kit=job/'workflow'
    shutil.copytree(core,kit,ignore=shutil.ignore_patterns('.git','__pycache__'))
    hashes={f.relative_to(kit).as_posix():hashlib.sha256(f.read_bytes()).hexdigest()
            for f in sorted(kit.rglob('*')) if f.is_file()}
    assert hashlib.sha256((json.dumps(hashes,indent=2,sort_keys=True)+'\n').encode()).hexdigest()==json.loads((ROOT/'arms.json').read_text())['digests']['sstack']
    (job/'bin').mkdir()
    (job/'bin/python3').symlink_to(python)
    for name in ('codex','claude','cursor-agent'):
        (job/'bin'/name).symlink_to(guards/name)
    def run(*args):
        return subprocess.check_output(args,cwd=repo,text=True,env={**os.environ,
            'GIT_CONFIG_GLOBAL':os.devnull,'GIT_CONFIG_NOSYSTEM':'1','PYTHONDONTWRITEBYTECODE':'1',
            'PATH':str(job/'bin')+os.pathsep+os.environ['PATH']}).strip()
    run('git','init','-q','-b','main')
    for k,v in [('user.name','bench'),('user.email','bench'),('core.hooksPath',os.devnull),('commit.gpgsign','false')]:
        run('git','config',k,v)
    run('git','add','.')
    run('git','commit','-qm','Initial project')
    cli=kit/'bin/factory'
    run(cli,'setup','--portable')
    run(cli,'config','set-checks','--test','python3 -B -m unittest')
    run(cli,'setup','--portable','--commit')
    health=json.loads(run(cli,'doctor'))
    assert health['healthy'] and health['profile']=='portable'
    assert not run('git','status','--porcelain')
    for d in ('bin/factory','bin/sstack','readout','left'):
        shutil.copyfile(ROOT/('timer.py' if '/' in d else d),job/d)
        (job/d).chmod(0o755)
    raw,extra,elapsed=intake(app,view)
    (job/'intake.txt').write_text(raw+extra)
    (job/'kickoff.md').write_text((ROOT/'kickoff.md').read_text().replace('ROOT',str(job)))
    return dict(slot=slot,app=app,view=view,setup_ns=time.perf_counter_ns()-started,view_ns=elapsed,
                bytes_added=len(extra.encode()),base_tree=run('git','rev-parse','HEAD^{tree}'),
                intake=hashlib.sha256((raw+extra).encode()).hexdigest())


if __name__=='__main__':
    for slot in SLOTS:
        print(json.dumps(prepare(*(Path(a).absolute() for a in sys.argv[1:]),slot),sort_keys=True),flush=True)
