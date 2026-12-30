"""Post hoc. Hold product code fixed, vary which first release's suite it inherits."""
from pathlib import Path
import json,shutil,sys,subprocess,tempfile
from audit import HERE, last

def run(suite,product):
    with tempfile.TemporaryDirectory() as temp:
        shutil.copy(last(product+'2')/'coil.py',temp)
        for f in last(suite+'1').glob('test_*.py'):
            shutil.copy(f,temp)
        return json.loads(subprocess.check_output([sys.executable,'-IB',str(HERE/'audit.py'),'base'],
                         cwd=temp,timeout=12,text=True))


if __name__=='__main__':
    slots=json.loads((HERE/'arms.json').read_text())['slots']
    data={}
    for slot,name in slots.items():
        row={arm:run(slot,product) for product,arm in slots.items()}
        data[name]=row
    print(json.dumps(dict(schema=1,by_first_suite=data),indent=2,sort_keys=True))
