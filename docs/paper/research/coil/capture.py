"""Archive the observed code and reports. Inspect these sources before replay."""
import json, subprocess, sys, re
from pathlib import Path

def save(path, a):
    path.write_text(json.dumps(a,indent=2,sort_keys=True)+'\n')

job=Path(sys.argv[1]).resolve()
out=Path(__file__).resolve().parent/'records'/job.name
out.mkdir()
clock=json.loads((job/'clock.json').read_text())
repo=job/'repo'
def git(*a):
    return subprocess.check_output(['git',*a],cwd=repo)
for index,item in enumerate(clock['heads']):
    folder=out/str(index)
    folder.mkdir()
    rev=item['head']
    files=git("ls-tree","--name-only",rev).decode().splitlines()
    item['paths']=files
    for name in files:
        if name.endswith(('.py','.md')) and name not in ('backlog.md','README.md','CLAUDE.md','AGENTS.md'):
            assert re.fullmatch(r'[a-zA-Z0-9_.-]+',name)
            (folder/name).write_bytes(git("show",f"{rev}:{name}"))
    assert (folder/'coil.py').exists()
    item['changed']=git("diff","--name-only",clock['base'],rev).decode().splitlines()
for stream in ['desk','commands']:
    path=job/(stream+'.jsonl')
    clock[stream]=[json.loads(line) for line in path.read_text().splitlines()] if path.is_file() else []
clock['reports']=[]
if clock['arm']=='sstack':
    run=repo/'.factory/runs'/('shift'+str(clock['phase'])+'.json')
    if run.exists():
        for e in json.loads(run.read_text())['history']:
            if e['event'] in ('report','verdict'):
                d=e['detail']
                clock['reports'].append(dict(event=e['event'],verdict=d.get('verdict'),head=d.get('head')))
clock['post_head']=git('rev-parse','HEAD').decode().strip()
clock['dirty']=bool(git('status','--porcelain').strip())
save(out/'record.json',clock)
print(job.name,len(clock['heads']),clock['dirty'],clock['reports'])
