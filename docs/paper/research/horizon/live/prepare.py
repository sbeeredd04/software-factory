"""Prepare four workflow copies in a new private parent. Never run in participant checkouts."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import operate

def run(root, *cmd):
    return subprocess.check_output(cmd, cwd=root/"work", text=True)

def digest(root):
    rows = {p.relative_to(root).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(root.rglob("*")) if p.is_file() and not {".git","__pycache__"}.intersection(p.parts)}
    return hashlib.sha256((json.dumps(rows,indent=2,sort_keys=True)+"\n").encode()).hexdigest()

def prepare(root, workflow, plugin=None):
    operate.prepare(root)
    work = root/"work"
    for k,v in (("user.name","bench"),("user.email","bench"),("commit.gpgsign","false"),("core.hooksPath","/dev/null")):
        run(root,"git","config",k,v)
    shutil.copyfile(HERE/"inbox.py", root/"inbox.py")
    (root/"bin").mkdir()
    if plugin:
        target = root/"workflow"
        shutil.copytree(plugin, target, ignore=shutil.ignore_patterns(".git", "__pycache__"))
        assert digest(target) == json.loads((HERE/"arms.json").read_text())["digests"][workflow]
    if workflow == "short":
        shutil.copyfile(HERE/"short.md", root/"short.md")
    if workflow == "sstack":
        cli = target/"bin/sstack"
        run(root,cli,"setup","--portable")
        run(root,cli,"config","set-checks","--test","python3 -m unittest")
        run(root,cli,"setup","--portable","--commit")
        health = json.loads(run(root,cli,"doctor"))
        assert health["healthy"] and health["profile"]=="portable"
        for name in ("sstack","factory"):
            adapter = root/"bin"/name
            timer = (HERE.parents[1]/"delivery/receipt_timer.py").read_text()
            assert timer.count('root/"repo"')==1
            adapter.write_text(timer.replace('root/"repo"', 'root/"work"'))
            adapter.chmod(0o755)
    run(root,"python3","-B","-m","unittest")
    assert not run(root,"git","status","--porcelain")
    for filename in (HERE.parent/"starter").glob("*"):
        if filename.is_file():
            assert filename.read_bytes() == (work/filename.name).read_bytes()

if __name__=="__main__":
    parent, core, pinned = map(lambda x:Path(x).resolve(),sys.argv[1:])
    arms = json.loads((HERE/"arms.json").read_text())
    for slot, workflow in arms["slots"].items():
        start = time.monotonic()
        prepare(parent/slot, workflow, {"sstack":core,"pstack":pinned}.get(workflow))
        print(slot, round(time.monotonic()-start,3))
