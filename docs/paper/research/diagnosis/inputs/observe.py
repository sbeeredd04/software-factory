"""Collect changed file contents. Does not launch a worker or execute submissions."""
import json
from pathlib import Path
import sys
import time

base = Path(sys.argv[1])
here = Path(__file__).resolve().parents[1]
plan = json.loads((here/"layout.json").read_text())["trials"]
open_jobs = set(plan)
seen = {}
while open_jobs:
    for key in list(open_jobs):
        job = base/key
        start = job/".start"
        if not start.is_file() or not start.stat().st_size:
            continue
        epoch = int(start.read_text())
        unit = plan[key]
        baseline = (here/"inputs"/unit["product"]/unit["version"]/"app.py").read_text()
        data=seen.setdefault(key,dict(schema=1,changed=[],end=None,max_gap=0,previous=0))
        try:
            src = (job/"app.py").read_text()
        except (FileNotFoundError, UnicodeError):
            continue
        now=round((time.monotonic_ns()-epoch)/1e9,4)
        data["max_gap"]=max(data["max_gap"],round(now-data["previous"],4))
        data["previous"]=now
        events=data["changed"]
        if src and src != (events[-1]["source"] if events else baseline) and now <= 120:
            events.append(dict(seconds=now,source=src))
        end=job/".end"
        if now>120 or (end.is_file() and end.stat().st_size):
            if end.exists() and end.stat().st_size:
                data["end"]=float(end.read_text())
            log=job/".log"
            data["probes"]=[json.loads(r) for r in log.read_text().splitlines()] if log.exists() else []
            data.pop("previous")
            output=here/"observed"/(key+".json")
            with output.open("x") as f:
                print(json.dumps(data,indent=2,sort_keys=True),file=f)
            print(key,len(events),data["end"],data["max_gap"],flush=True)
            open_jobs.remove(key)
    time.sleep(.04)
