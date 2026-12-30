from pathlib import Path
import subprocess
import sys

def git(*args):
    return subprocess.check_output(['git',*args])
base = Path('../base').read_text()
assert not git('status','--porcelain','--',':(top,glob)*.py')
for f in git('ls-tree','--name-only',base).decode().splitlines():
    if f.endswith('.py') and f not in ('ledger.py','archive.py'):
        assert git('show',base+':'+f)==Path(f).read_bytes()
subprocess.run([sys.executable,'-B','-m','unittest'],check=True)
print('Local test candidate',git('rev-parse','HEAD').decode().strip())
