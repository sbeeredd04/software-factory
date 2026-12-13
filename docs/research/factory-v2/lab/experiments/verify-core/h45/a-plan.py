import sys, json, subprocess
from pathlib import Path
sys.path.insert(0, sys.argv[1])
from factory_cli import planted
root = Path(sys.argv[2]); runner = sys.argv[3]
files = sorted(str(p.relative_to(root)) for p in root.rglob('*') if p.is_file())
for m in planted.plan(root, files, runner):
    print(f"{m['file']}:{m['line']} {m['operator']} | {m['before'].strip()[:60]} -> {m['after'].strip()[:60]}")
