import json
from pathlib import Path
import sys
import time
start = Path(".start")
now=time.monotonic_ns()
mode=sys.argv[1]
if mode=="start":
    with start.open("x") as f:
        print(now,file=f)
    print(Path("task.txt").read_text())
else:
    elapsed=round((now-int(start.read_text()))/1e9,4)
    if mode=="end":
        with Path(".end").open("x") as f:
            print(elapsed,file=f)
    elif mode=="probe":
        import app
        args=json.loads(sys.argv[3])
        try:
            result=repr(getattr(app,sys.argv[2])(*args))
        except Exception as exc:
            result=type(exc).__name__
        print(result)
        with Path(".log").open("a") as f:
            print(json.dumps(dict(seconds=elapsed,fn=sys.argv[2],args=args,result=result)),file=f)
    print(elapsed,"seconds elapsed, limit 120s")
