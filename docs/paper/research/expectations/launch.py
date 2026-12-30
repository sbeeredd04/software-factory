"""Independent clock, including initial dispatch. Stop after confirmed worker return or deadline."""
from pathlib import Path
import sys,time,subprocess,json
job=Path(sys.argv[1]).resolve()
def head():
    return subprocess.check_output(['git','rev-parse','HEAD'],cwd=job/'repo',text=True).strip()
data=dict(schema=1,base=head(),limit=300,heads=[])
with (job/'epoch').open('x') as f:
    epoch=time.time_ns()
    f.write(str(epoch))
print('Started',job.name,flush=True)
prev=gap=0
while True:
    target=head()
    t=(time.time_ns()-epoch)/1e9
    assert t>=prev
    gap=max(gap,t-prev)
    if t>300:break
    prev=t
    if not data['heads'] or target!=data['heads'][-1]['head']:
        data['heads'].append(dict(time=round(t,4),head=target))
        print(job.name,round(t,2),target[:8],flush=True)
    if (job/'finished').exists():break
    time.sleep(.20)
data.update(max_gap=round(gap,4),last_sample=round(prev,4))
(job/'clock.json').write_text(json.dumps(data,indent=2,sort_keys=True)+'\n')
