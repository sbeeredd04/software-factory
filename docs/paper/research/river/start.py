from pathlib import Path
import time,subprocess,sys,json
here=Path(__file__).parent.resolve()
name=sys.argv[1]
job=here.parent/'rivers'/name
seconds=dict(solo=180,south=75,team=105)[name]
prompt=[(here/'common.txt').read_text()]
if name!='south': prompt.append((here/'lead.txt').read_text())
prompt.append((here/(name+'.txt')).read_text())
(job/'kickoff.md').write_text('\n'.join(prompt).replace('ROOT',str(job)).replace('LIMIT',str(seconds)))
def head():
    return subprocess.check_output(['git','rev-parse','HEAD'],cwd=job/'repo',text=True).strip()
d=dict(schema=1,limit=seconds,base=head(),heads=[])
with (job/'epoch').open('x') as f:
    epoch=time.time_ns()
    f.write(f"{epoch} {seconds}\n")
print('started',name,flush=True)
prev=0
gap=0
while True:
    rev=head()
    t=(time.time_ns()-epoch)/1e9
    assert t>=prev
    gap=max(gap,t-prev)
    if t>seconds:break
    prev=t
    if not d['heads'] or d['heads'][-1]['head']!=rev:
        d['heads'].append(dict(head=rev,time=round(t,4)))
        print(name,round(t,2),rev[:9],flush=True)
    time.sleep(.17)
d['max_gap']=round(gap,4)
with (job/'partial').open('x') as f:json.dump(d,f)
(job/'partial').rename(job/'clock.json')
