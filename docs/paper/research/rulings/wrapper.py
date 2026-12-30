#!/usr/bin/env python3
"""Local read-only entries with observation of call order and returned bytes."""
import json
from pathlib import Path
import subprocess
import sys
import time

home=Path(__file__).resolve().parent.parent
args=sys.argv[1:]
if args not in (["assignment","edition"],["assignment"],["intent","show"]):
    raise SystemExit("Available: ./sstack assignment edition and ./sstack intent show")
start=time.time_ns()
result=subprocess.run([home.joinpath("entry").resolve(),*args],capture_output=True)
row=dict(args=args,start=start,end=time.time_ns(),code=result.returncode,size=len(result.stdout))
with open(home/"calls","a") as f:
    print(json.dumps(row),file=f)
sys.stdout.buffer.write(result.stdout)
sys.stderr.buffer.write(result.stderr)
raise SystemExit(result.returncode)
