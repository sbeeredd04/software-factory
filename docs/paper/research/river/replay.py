"""Run only after reviewing saved submissions. Executes their Python tests."""
from itertools import product
import sys, tempfile,json,shutil,subprocess
from pathlib import Path
from grade import score
from timer import confirmed
HERE=Path(__file__).resolve().parent


def run(name):
    p=HERE/'records'/name
    data=json.loads((p/'record.json').read_text())
    end=data['heads'][-1]['head']
    reports=[e['head'] for e in data['events'] if e['event']=='report' and e['verdict']=='pass']
    passed=any(e['event']=='verdict' and e['verdict']=='pass' for e in data['events'])
    out={'timed_close':passed and confirmed(data['commands'],end,reports,data['limit']*10**9) if name!='south' else None,
         'timeline':[],'first_shared':None,'first_full':None}
    for i,pt in enumerate(data['heads']):
        folder=p/str(i)
        assert pt['time']<=data['limit']
        t=round(pt['time']+data['offset'],4)
        checks=score(folder)
        assert len(checks)==17
        intact=(folder/'test_existing.py').read_bytes()==(HERE/'starter/test_existing.py').read_bytes()
        tests=subprocess.run([sys.executable,'-B','-m','unittest'],cwd=folder,capture_output=True,timeout=10)
        ok=intact and tests.returncode==0
        out['timeline'].append(dict(elapsed=t,groups=checks,suite=ok,count=sum(checks.values())))
        if ok and checks['baseline'] and checks['shared']:
            if out['first_shared'] is None:out['first_shared']=t
            if all(checks.values()) and out['first_full'] is None:out['first_full']=t
    return out


def mixtures():
    result={}
    for bits in product([0,1],repeat=3):
        with tempfile.TemporaryDirectory() as d:
            for b,file in zip(bits,('common.py','north.py','south.py')):
                shutil.copy(HERE/('solution' if b else 'starter')/file,d)
            result[''.join(map(str,bits))]=score(Path(d))
    return result


if __name__=='__main__':
    print(json.dumps(dict(schema=1,workers={k:run(k) for k in ['south','team','solo']},
                          controls=mixtures()),indent=2,sort_keys=True))
