"""Collect measured shifts after their local clocks have closed."""
from pathlib import Path
import json
import os
import subprocess
import sys
import time
from replay import load,save

def capture(job,dest):
    repo=job/'repo'
    env=dict(PATH=os.environ['PATH'],HOME=str(job),GIT_CONFIG_NOSYSTEM='1',PYTHONDONTWRITEBYTECODE='1')
    def git(*args):
        return subprocess.check_output(['git','--literal-pathspecs',*args],cwd=repo,env=env)
    dest.mkdir()
    clock=load(job/'clock.json')
    commands=[json.loads(r) for r in (job/'commands.jsonl').read_text().splitlines()]
    final=git('rev-parse','HEAD').decode().strip()
    setup=load(job/'setup.json')
    events=[(c['end'],c['after']) for c in commands if c['stage'] in ('commit','offer') and c['after']]
    events.extend((h['time'],h['head']) for h in clock['heads'])
    revisions=list(dict.fromkeys([setup['base'],*(sha for _,sha in sorted(events)),final]))
    names={'TASK.md','test_base.py','queue_view.py','test_queue.py'}
    for rev in revisions:
        target=dest/rev
        target.mkdir()
        files=git('ls-tree','--name-only',rev).decode().splitlines()
        if any(f not in names and not f.startswith('.') for f in files):
            raise ValueError('Unexpected product files')
        for path in names.intersection(files):
            (target/path).write_bytes(git('show',rev+':'+path))
    clean=not git('status','--porcelain','--',*sorted(names))
    responses=[load(f) for f in sorted((job/'batches').glob('*.json'))]
    data=dict(schema=1,final=final,clean=clean,clock=clock,commands=commands,revisions=revisions,
              responses=responses,setup=setup,epoch_ns=int((job/'epoch').read_text().split()[0]),
              dispatch=load(job/'dispatch.json'))
    save(dest/'record.json',data)
    save(dest/'packet.json',load(job/'packet.json'))
    before=time.monotonic_ns()
    note=json.loads(subprocess.check_output([str(job/'workflow/bin/factory'),'improve','--brief'],cwd=repo,env=env))
    assert note['read_only']
    save(dest/'followup.json',dict(schema=1,elapsed_s=(time.monotonic_ns()-before)/1e9,
               runs=note['runs_examined'],recommendations=len(note['recommendations'])))
    print(job.name,len(revisions),len(responses),clock['ended'],clean)

if __name__=='__main__':
    for name in sys.argv[1:]:
        base=Path(__file__).resolve().parent
        (base/'saved').mkdir(exist_ok=True)
        capture(base/'live'/name,base/'saved'/name)
