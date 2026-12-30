"""Replay product checks on the recorded synthetic Python files. Inspect files before executing."""
from pathlib import Path
import copy,hashlib,importlib.util,json,subprocess,sys,tempfile,shutil,re
from judge import measure
here=Path(__file__).resolve().parent
def product(path):
    spec=importlib.util.spec_from_file_location('bins',path/'bins.py')
    module=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module
def matches(m,name,args,expected):
    frozen=copy.deepcopy(args)
    try:
        v=getattr(m,name)(*args)
        return v==expected and type(v) is type(expected) and args==frozen
    except Exception:return False
def audit(m):
    ev=[('in','A',13),('in','LAB-a',90),('other','Z',26),('in','lab-a',14),('in','R',12),('in','A',1),('in','X',17)]
    return dict(
       balances=matches(m,'balances',[ev],{'A':14,'LAB-a':90,'lab-a':14,'R':12,'X':17}),
       exact=matches(m,'received',[ev,'A'],14),
       absent=matches(m,'received',[ev,'a'],0),
       other=matches(m,'received',[ev,'Z'],0),
       empty_flags=matches(m,'audit_flags',[[]],[]),
       boundary=matches(m,'audit_flags',[[('in','A',12),('in','B',13)]],[(1,'count-again')]),
       exclusion=matches(m,'audit_flags',[[('in','LAB-a',20),('in','lab-a',13),('out','B',23)]],[(1,'count-again')]),
       positions=matches(m,'audit_flags',[ev],[(0,'count-again'),(3,'count-again'),(6,'count-again')]))
def run():
    rows=json.loads((here/'observations.json').read_text())
    scores={}
    for name,row in rows.items():
        src=here/'snapshots'/name
        for p,h in row['artifacts'].items():
            if hashlib.sha256((src/p).read_bytes()).hexdigest()!=h:raise ValueError(name+' '+p)
        m=product(src)
        if row['group'] in ('first','openfirst','second','opensecond'):
            tests=measure(m)
            if row['group'].endswith('first'):del tests['W2']
        else:tests={'recovery':audit(m)}
        flags=[b for g in tests.values() for b in g.values()]
        with tempfile.TemporaryDirectory() as temp:
            for filename in ('bins.py','pricing.py','test_bins.py'):shutil.copy2(src/filename,temp)
            res=subprocess.run([sys.executable,'-B','-m','unittest','discover'],cwd=temp,capture_output=True,text=True,timeout=8)
            n=re.search(r'Ran (\d+) test',res.stderr)
        scores[name]=dict(checks=tests,independent_passes=sum(flags),independent_total=len(flags),local_tests=int(n[1]) if n else None,local_ok=res.returncode==0,pricing_unchanged=(src/'pricing.py').read_bytes()==(here/'starter'/'pricing.py').read_bytes())
    return scores
if __name__=='__main__':print(json.dumps(run(),sort_keys=True,indent=2))

