"""Freeze the completed checkouts separately from live samples."""
from pathlib import Path
import json
import sys
from hashlib import sha256

def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def record(job, setting):
    start = job/".start"
    end = job/".end"
    src = job/"app.py"
    inputs = Path("inputs")/setting["product"]
    task = [inputs.parent/"request.txt"]
    if setting["noise"]:
        task.append(inputs/"history.txt")
    if setting["advice"]:
        task.append(inputs.parent/"advice.txt")
    assert (job/"task.txt").read_text()=="\n".join(p.read_text() for p in task)
    for name in ["SPEC.md","check.py"]:
        assert digest(inputs/setting["version"]/name)==digest(job/name)
    assert digest(job/"clock.py")==digest(inputs.parent/"clock.py")
    assert start.stat().st_mtime_ns <= src.stat().st_mtime_ns <= end.stat().st_mtime_ns
    return dict(source=src.read_text(), elapsed_by_file=round((end.stat().st_mtime_ns-start.stat().st_mtime_ns)/1e9,4),
                elapsed_by_worker=float(end.read_text()))


if __name__=="__main__":
    settings=json.loads(Path("layout.json").read_text())["trials"]
    rows={k:record(Path(sys.argv[1])/k,s) for k,s in settings.items()}
    print(json.dumps(dict(schema=1,terminal=rows),indent=2,sort_keys=True))
