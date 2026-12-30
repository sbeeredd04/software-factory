"""Start before dispatch and collect the terminal file after the worker stops."""
from pathlib import Path
import json
import sys
import time
import subprocess
from setup import layout

home=Path(sys.argv[1]).resolve()
method=sys.argv[2]
for key in sys.argv[3:]:
    slot=home/key
    project=slot/"work"
    stamp=slot/"start"
    if method=="start":
        assert not (project/"result.json").exists() and not (slot/"calls").exists()
        with stamp.open("x") as f:
            print(time.time_ns(),file=f)
        print(key,"started")
    else:
        t0=int(stamp.read_text())
        target=project/"result.json"
        t1=target.stat().st_mtime_ns if target.is_file() else time.time_ns()
        calls=[]
        if (slot/"calls").exists():
            for raw in (slot/"calls").read_text().splitlines():
                row=json.loads(raw)
                for which in ("start","end"):
                    row[which]=round((row[which]-t0)/1e9,6)
                calls.append(row)
        valid=t1>=t0 and all(0<=r["start"]<=r["end"]<=150 for r in calls)
        def git(*args):
            return subprocess.check_output(["git",*args],cwd=project,text=True).strip()
        clean=git("rev-parse","HEAD")== (slot/"head").read_text() and not git("diff","HEAD","--name-only")
        try:
            value=json.loads(target.read_text())
        except (OSError,ValueError):
            value={}
        row=dict(schema=1,elapsed=round((t1-t0)/1e9,6),calls=calls,history_intact=clean,valid=valid,output=value)
        with (Path(__file__).parent/"records"/(key+".json")).open("x") as f:
            print(json.dumps(row,sort_keys=True,indent=2),file=f)
        print(key,clean,valid,row["elapsed"],len(calls),value==__import__("setup").case(layout[key][0])["expected"])
