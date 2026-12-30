from pathlib import Path
import subprocess
import sys

def git(*args):
    return subprocess.check_output(['git',*args])
assert not git('status','--porcelain','--','*.json','*.txt','*.py','TASK.md',':!.factory/**')
base=Path('../base').read_text()
for f in ('TASK.md','cases.json','test_base.py'):
    assert git('show',base+':'+f)==Path(f).read_bytes()
for f in ('decisions.json','catalog.txt','test_decisions.py'):
    assert git('show','HEAD:'+f)==Path(f).read_bytes()
subprocess.run([sys.executable,'-B','-m','unittest'],check=True)
print('Local offer',git('rev-parse','HEAD').decode().strip())
