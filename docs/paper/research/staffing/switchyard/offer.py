from pathlib import Path
import subprocess
import sys

def git(*args):
    return subprocess.check_output(['git',*args])
base=Path('../base').read_text()
assert Path('../complete').is_file()
for f in ('TASK.md','test_base.py'):
    assert git('show',base+':'+f)==Path(f).read_bytes()
for f in ('queue_view.py','test_queue.py'):
    assert git('show','HEAD:'+f)==Path(f).read_bytes()
subprocess.run([sys.executable,'-B','-m','unittest'],check=True)
print('Local offer',git('rev-parse','HEAD').decode().strip())
