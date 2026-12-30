"""Prepare equivalent catalog checkouts and locally rendered advisory timelines."""
from pathlib import Path
import json
import os
import shutil
import sys
import subprocess
import time

from design.cases import cases,truth
from replay import readers,changes,packet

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
    shutil.copytree(here/'starter',repo)
    (job/'batches').mkdir()
    tools.mkdir()
    (tools/'python3').symlink_to(sys.executable)
    for f in ('claude','codex','cursor-agent'):
        (tools/f).symlink_to(guards/f)
    for f in ('bench','clock.py','offer.py','feed.py'):
        shutil.copyfile(here/f,job/f)
    (job/'bench').chmod(0o755)
    for f in ('factory','sstack'):
        (tools/f).symlink_to('../bench')
    shutil.copytree(kernel,kit,ignore=shutil.ignore_patterns('__pycache__','.git'))
    data=cases(domain)
    compare=readers(kernel)[policy]
    began=time.monotonic_ns()
    rows=changes(data,truth(domain),compare)
    elapsed_feed=(time.monotonic_ns()-began)/1e9
    save(job/'packet.json',packet(data,rows))
    (job/'kickoff').write_text((here/'KICKOFF').read_text().replace('ROOT',str(job)))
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
    save(job/'setup.json',dict(schema=1,name=name,limit=300,base=base,feed_s=elapsed_feed,
          setup_s=(time.monotonic_ns()-start)/1e9-elapsed,opening_review_s=elapsed))
    print(name,len(rows),'updates',flush=True)

if __name__=='__main__':
    root,kernel,guards=map(lambda p: Path(p).resolve(),sys.argv[1:4])
    for domain in ('amber','cedar'):
        for policy in (('ticket','linked') if domain=='amber' else ('linked','ticket')):
            prepare(root,kernel,guards,domain,policy)
        for filename in ('TASK.md','queue_view.py','test_base.py'):
            assert (root/(domain+'ticket')/'repo'/filename).read_bytes()==(root/(domain+'linked')/'repo'/filename).read_bytes()
