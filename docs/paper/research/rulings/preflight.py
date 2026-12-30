"""Restore setup directories omitted by a clone. Keep all tracked bytes intact."""
from pathlib import Path
import json
import subprocess
import sys
from setup import layout

for slot in layout:
    home=Path(sys.argv[1]).resolve()/slot
    def run(*args):
        return subprocess.check_output(args,cwd=home/"work",text=True)
    def kernel(*args):
        return json.loads(run((home/"entry").resolve(),*args))
    kernel("repair")
    assert kernel("doctor")["healthy"]
    assert not run("git","diff","HEAD","--name-only")
    assert not (home/"calls").exists() and not (home/"work/result.json").exists()
    assert kernel("assignment","edition")["runtime"]=="configured"
    print(slot,"OK")
