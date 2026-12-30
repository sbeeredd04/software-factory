from pathlib import Path
import json,sys,subprocess
root=Path(__file__).parent.resolve()
runs=root.parent/'rivers'
def save(p,obj):
    p.write_text(json.dumps(obj,indent=2,sort_keys=True)+'\n')
def start(name):
    return int((runs/name/'epoch').read_text().split()[0])
for name in sys.argv[1:]:
    path=runs/name
    repo=path/'repo'
    out=root/'records'/name
    out.mkdir(parents=True)
    data=json.loads((path/'clock.json').read_text())
    data['offset']=round((start(name)-start('south'))/1e9,4) if name=='team' else 0
    data['joined']=[json.loads(line) for line in (path/'join.log').read_text().splitlines()] if (path/'join.log').exists() else []
    data['commands']=[json.loads(line) for line in (path/'commands.jsonl').read_text().splitlines()] if (path/'commands.jsonl').exists() else []
    data['events']=[]
    run=repo/'.factory/runs/river.json'
    if run.exists():
        for e in json.loads(run.read_text())['history']:
            if e['event'] in ('verdict','report'):
                d=e['detail']
                data['events'].append(dict(event=e['event'],head=d.get('head'),verdict=d.get('verdict')))
    def git(*cmd):
        return subprocess.check_output(['git',*cmd],cwd=repo)
    data['post_head']=git('rev-parse','HEAD').decode().strip()
    for i,point in enumerate(data['heads']):
        p=out/str(i)
        p.mkdir()
        point['diff']=git('diff','--name-only',data['base'],point['head']).decode().splitlines()
        for file in git('ls-tree','--name-only',point['head']).decode().splitlines():
            if file.endswith('.py'):
                (p/file).write_bytes(git('show',point['head']+':'+file))
    save(out/'record.json',data)
    print(name,len(data['heads']),data['joined'],data['events'])
