"""Save project submissions and evidence without credentials or local paths."""
from pathlib import Path
import json,sys,subprocess
from prepare import ROOT,SLOTS

def save(f,d):
    f.write_text(json.dumps(d,sort_keys=True,indent=2)+'\n')


def capture(job):
    slot=job.name
    app,view=SLOTS[slot]
    p=ROOT/'records'/slot
    p.mkdir()
    repo=job/'repo'
    def git(*args):
        return subprocess.check_output(['git',*args],cwd=repo)
    def load(key):
        return json.loads((job/key).read_text())
    clock=load('clock.json')
    clock['reads']=[float(k) for k in (job/'reads').read_text().split()] if (job/'reads').exists() else []
    clock['commands']=[json.loads(line) for line in (job/'commands.jsonl').read_text().splitlines()] if (job/'commands.jsonl').exists() else []
    clock['post_head']=git('rev-parse','HEAD').decode().strip()
    clock['dirty']=git('status','--porcelain').decode().splitlines()
    clock['runtime']=[]
    run=repo/'.factory/runs/update.json'
    if run.exists():
        state=json.loads(run.read_text())
        for e in state['history']:
            d=e.get('detail') or {}
            clock['runtime'].append(dict(phase=e['phase'],event=e['event'],verdict=d.get('verdict') if type(d) is dict else None))
    clock['history']=git('rev-list','--reverse',clock['base']+'..'+clock['heads'][-1]['head']).decode().splitlines()
    for i,point in enumerate(clock['heads']):
        f=p/str(i)
        f.mkdir()
        h=point['head']
        point['changed']=git('diff','--name-only',clock['base'],h).decode().splitlines()
        for name in git('ls-tree','--name-only',h).decode().splitlines():
            if name.endswith(('.md','.py','.json')):
                (f/name).write_bytes(git('show',h+':'+name))
    save(p/'record.json',clock)
    print(slot,len(clock['heads']),len(clock['history']),clock['runtime'][-2:])


if __name__=='__main__':
    for d in sys.argv[1:]:
        capture(Path(d).resolve())
