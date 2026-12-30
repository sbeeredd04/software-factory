"""Start before revealing the kickoff. No model or host controls."""
from pathlib import Path
import json, subprocess, sys, time

here = Path(__file__).resolve().parent
job = Path(sys.argv[1]).resolve()
slot, phase = job.name
arm = json.loads((here/'arms.json').read_text())['slots'][slot]
assert (job/'phase').read_text().strip()==phase
repo = job/'repo'
prompt = (here/'kickoff.md').read_text()
if arm != 'vanilla':
    prompt += '\n' + (here/(arm+'.md')).read_text()
(job/'kickoff.md').write_text(prompt.replace('ROOT',str(job)).replace('PHASE',phase))
def head():
    return subprocess.check_output(['git','rev-parse','HEAD'], cwd=repo,text=True).strip()
old = head()
last = None
data = {'schema':1,'arm':arm,'phase':int(phase),'limit':180,'base':old,'heads':[]}
with (job/'epoch').open('x') as f:
    start = time.time_ns()
    f.write(f'{start} 180\n')
print(job.name, arm, 'started', flush=True)
latest = 0
gap = 0
while True:
    rev = head()
    t = (time.time_ns()-start)/1e9
    assert t>=latest
    gap = max(gap,t-latest)
    if t>180:
        break
    latest = t
    if rev != last:
        data['heads'].append({'time':round(t,4),'head':rev})
        last = rev
        print(job.name,round(t,2),rev[:8],flush=True)
    time.sleep(.19)
data.update(last_sample=round(latest,4),max_gap=round(gap,4))
(job/'clock.json').write_text(json.dumps(data,indent=2,sort_keys=True)+'\n')
