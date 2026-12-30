"""Run on reviewed Python sources only. Temporary working directories do not sandbox code."""
from copy import deepcopy
import contextlib, io, json, os, pathlib, shutil, subprocess, sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import oracle, reference

HERE = Path(__file__).resolve().parent

def planners(coil):
    wins=[]
    for name, examples in reference.cases().items():
        for raw in examples:
            data=deepcopy(raw)
            expected=reference.query(name,deepcopy(raw))
            try:
                actual=coil.query(name,data)
                if not oracle._same(data,raw) or not oracle._same(actual,expected):
                    break
            except BaseException:
                break
        else:
            wins.append(name)
    return sorted(wins)

def perturb(coil, mode):
    if mode=='consume' and hasattr(coil,'consume'):
        original=coil.consume
        def broken(stock, receipts):
            value=original(stock,receipts)
            if len(set(r[0] for r in receipts))!=len(receipts):
                return stock
            return value
        coil.consume=broken
    elif mode in ('edge','silk','linen','pending') and hasattr(coil,'card'):
        original=coil.card
        def broken(material,width,marks):
            value=original(material,width,marks).copy()
            if mode=='pending' and material=='cotton' and marks==2:
                value.update(grade='sale',pending=[])
            if ((mode=='edge' and material!='silk' and width==80) or
                (mode=='silk' and material=='silk' and width<80) or
                (mode=='linen' and material=='linen' and width==95)):
                value['route']='bench' if value['route']=='cart' else 'cart'
            return value
        coil.card=broken

def one(mode,phase):
    sys.path.insert(0,os.getcwd())
    import coil
    if mode=='product':
        return {'groups':oracle.score(coil,phase),'queries':planners(coil)}
    perturb(coil,mode)
    s=unittest.defaultTestLoader.discover(".","test_*.py")
    r=unittest.TextTestRunner(stream=io.StringIO()).run(s)
    return dict(count=r.testsRun,ok=r.wasSuccessful() and not r.skipped and not r.expectedFailures,
                failures=len(r.failures),errors=len(r.errors))

def grade(folder,phase,full):
    with tempfile.TemporaryDirectory() as t:
        for file in folder.glob('*.py'):
            shutil.copy(file,t)
        def run(mode):
            try:
                p=subprocess.run([sys.executable,'-IB',str(Path(__file__).resolve()),mode,str(phase)],
                                 cwd=t,capture_output=True,text=True,timeout=12)
                if p.returncode==0:
                    return json.loads(p.stdout)
            except (subprocess.TimeoutExpired,ValueError):
                pass
            return None
        out=run('product')
        if out is None:
            raise ValueError('Check product grader and submission: '+str(folder))
        out['original']=(Path(t)/'test_coil.py').read_bytes()==(HERE/'starter/test_coil.py').read_bytes()
        if full:
            base=run('tests')
            out['tests']=base
            modes=['edge','silk'] if phase==1 else ['linen','pending','consume']
            out['detected']=[]
            if base and base['ok'] and base['count']>5 and out['original']:
                for mode in modes:
                    bad=run(mode)
                    if bad and bad['failures'] and not bad['errors'] and bad['count']==base['count']:
                        out['detected'].append(mode)
        return out

if __name__=='__main__':
    sys.path.insert(0,str(HERE))
    with contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):
        result=one(sys.argv[1],int(sys.argv[2]))
    print(json.dumps(result,sort_keys=True))
