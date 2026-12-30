"""Local work intake and submission receipts."""
from pathlib import Path
import time, sys, hashlib, subprocess, json
t = time.time()
action = sys.argv[1]
record = Path('.desk')
record.mkdir(exist_ok=True)
if action == 'open':
    with (record/'start').open('x') as f:
        f.write(str(t))
    print(Path('TASK.md').read_text(), Path('brief.txt').read_text(), sep='\n')
elif action == 'submit':
    with (record/'submission.json').open('x') as f:
        json.dump({str(p): p.read_text() for p in Path('app').rglob('*.py')}, f)
    with (record/'end').open('x') as f:
        f.write(str(time.time()))
    print('Saved')
elif action == 'check':
    check = subprocess.run([sys.executable,'-B','check.py'], capture_output=True, text=True, timeout=15)
    with (record/'checks.jsonl').open('a') as f:
        print(json.dumps(dict(start=t,end=time.time(),code=check.returncode,output=check.stdout+check.stderr)),file=f)
    print(check.stdout+check.stderr)
    raise SystemExit(check.returncode)
else:
    raise ValueError(action)
