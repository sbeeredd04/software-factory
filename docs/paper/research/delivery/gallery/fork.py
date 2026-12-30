"""Construct a separate recovery branch from the first committed, accepted report.

The observer and main history stay intact. Only the derived view truncates the
first trace. Never treat this prefix as another 240-second performance run.
"""
from pathlib import Path
import json
import shutil
import sys

from replay import HERE, read_trace, recorder, check, capture


def first_useful(log, score):
    for idx, row in enumerate(log["trace"][2:-1], 2):
        point = score(row["head"])
        if point["eligible"] and point["reports"]:
            return idx
    raise ValueError("no useful checkpoint")


def prefix(trace, idx):
    end = dict(trace[-1], final=trace[idx]["head"], derived_prefix=True)
    return trace[:idx+1]+[end]


def branch(work):
    check(False)
    out = work/"branch"
    out.mkdir()
    for arm in recorder.ARMS:
        (out/arm).symlink_to(work/arm)
        root = work/"first"/arm
        trace = read_trace(root)
        def grade(rev):
            return recorder.score(recorder.snapshots(root/"repo",rev)["files"],False)
        idx = first_useful({"trace":trace}, grade)
        target=out/"first"/arm
        target.mkdir(parents=True)
        (target/"repo").symlink_to(root/"repo")
        (target/"trace.jsonl").write_text("".join(json.dumps(t)+"\n" for t in prefix(trace,idx)))
        print(arm,trace[idx]["head"],trace[idx]["ns"])


def record(work):
    check(False)
    temp=work/"branch/cache"
    capture(work/"branch",temp,False)
    # Keep only follow-up evidence. The original first-release trace remains authoritative.
    out=HERE/"recovery"
    out.mkdir()
    for source in temp.iterdir():
        if "first-" not in source.name:
            source.rename(out/source.name)


def replay():
    main=HERE/"records"
    results=recorder.replay(main,False)
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        path=Path(tmp)
        for folder in (main,HERE/"recovery"):
            for f in folder.glob("*.json"):
                if "first-" not in f.name and (folder!=main or "second-" not in f.name):
                    dest=path/f.name
                    if dest.exists():
                        assert dest.read_bytes()==f.read_bytes()
                    else:
                        shutil.copyfile(f,dest)
        for arm in recorder.ARMS:
            key=f"first-{arm}.json"
            original=json.loads((main/key).read_text())
            idx=first_useful(original,lambda rev:results["scores"][original["snapshots"][rev]])
            original["trace"]=prefix(original["trace"],idx)
            (path/key).write_text(recorder.encode(original))
        data=recorder.replay(path,False)
        for result in data["arms"].values():
            result["checkpoint"]=result.pop("first")
            result["checkpoint"]["derived_prefix"]=True
        return data


if __name__=="__main__":
    if "--branch" in sys.argv:
        branch(Path(sys.argv[-1]).resolve())
    elif "--record" in sys.argv:
        record(Path(sys.argv[-1]).resolve())
    else:
        print(recorder.encode(replay()),end="")
