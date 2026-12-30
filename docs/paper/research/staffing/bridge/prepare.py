"""Build the input to each decision from six independent recovery exercises."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import json
import os
import shutil
import sys
import subprocess
import time

from design.cases import cases
import lease

here=Path(__file__).resolve().parent

def save(path,data):
    path.write_text(json.dumps(data,indent=2,sort_keys=True)+'\n')

def prepare(root,kernel,guards,domain,policy):
    start=time.monotonic_ns()
    name=domain+policy
    job=root/name
    job.mkdir()
    repo=job/'repo'
    kit=job/'workflow'
    tools=job/'bin'
    repo.mkdir()
    tools.mkdir()
    (tools/'python3').symlink_to(sys.executable)
    for f in ('claude','codex','cursor-agent'):
        (tools/f).symlink_to(guards/f)
    for f in ('bench','clock.py','offer.py'):
        shutil.copyfile(here/f,job/f)
    (job/'bench').chmod(0o755)
    for f in ('factory','sstack'):
        (tools/f).symlink_to('../bench')
    shutil.copytree(kernel,kit,ignore=shutil.ignore_patterns('__pycache__','.git'))
    rows=cases(domain)
    def restore(case):
        directory=job/case['ticket']
        evidence=lease.setup(directory,kit,case)
        case['receipts']=json.loads((directory/'receipts.json').read_bytes())
        return evidence
    with ThreadPoolExecutor(max_workers=6) as pool:
        proofs=list(pool.map(restore,rows))
    save(job/'recovery.json',proofs)
    save(repo/'cases.json',rows)
    labels=[c['label'] for c in rows]
    (repo/'catalog.txt').write_text('\n'.join(['# build queue',*labels[:3],'--- linked ---',*labels[3:],'# end of queue','']))
    shutil.copyfile(here/'test_base.py',repo/'test_base.py')
    shutil.copyfile(here/'TASK',repo/'TASK.md')
    option=''
    if policy=='V':
        shutil.copyfile(here/'lookup.py',job/'lookup.py')
        option='You also have ../bench lookup, an optional read-only matching view on these same records. You remain responsible for every decision.'
    (job/'kickoff').write_text((here/'KICKOFF').read_text().replace('ROOT',str(job)).replace('OPTION',option))
    env=dict(PATH=str(tools)+os.pathsep+os.environ['PATH'],HOME=str(job),
             GIT_CONFIG_NOSYSTEM='1',PYTHONDONTWRITEBYTECODE='1')
    def run(*cmd):
        return subprocess.check_output(cmd,cwd=repo,env=env,text=True).strip()
    run('git','init','-q','-b','main')
    for k,v in [('user.name','bench'),('user.email','bench@example.invalid'),('commit.gpgsign','false'),('core.hooksPath',os.devnull)]:
        run('git','config',k,v)
    run('git','add','.')
    run('git','commit','-qm','Initial build catalog')
    cli=kit/'bin/factory'
    run(cli,'setup','--portable')
    run(cli,'config','set-checks','--test','python3 -B -m unittest')
    run(cli,'setup','--portable','--commit')
    before=time.monotonic_ns()
    retro=json.loads(run(cli,'improve','--brief'))
    assert retro['read_only'] and not retro['runs_examined']
    elapsed=(time.monotonic_ns()-before)/1e9
    base=run('git','rev-parse','HEAD')
    assert not run('git','remote') and not run('git','status','--porcelain')
    (job/'base').write_text(base)
    save(job/'setup.json',dict(schema=1,name=name,limit=240,base=base,
          setup_s=(time.monotonic_ns()-start)/1e9-elapsed,opening_review_s=elapsed))
    print(name,len(proofs),'takeovers',flush=True)

if __name__=='__main__':
    root,kernel,guards=map(lambda p: Path(p).resolve(),sys.argv[1:4])
    for domain in ('kiln','loom'):
        for policy in ('CV' if domain=='kiln' else 'VC'):
            prepare(root,kernel,guards,domain,policy)
        for filename in ('TASK.md','cases.json','catalog.txt','test_base.py'):
            assert (root/(domain+'C')/'repo'/filename).read_bytes()==(root/(domain+'V')/'repo'/filename).read_bytes()
