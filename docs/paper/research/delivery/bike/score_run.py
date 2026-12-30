"""Archive observations and replay reviewed code, never agent sessions."""
from pathlib import Path
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

from freeze import check
from observe import read_trace
from atlas.receipts import summarize

HERE = Path(__file__).resolve().parent
ARMS = ("prior", "pstack", "candidate")


def encode(obj):
    return json.dumps(obj, indent=2, sort_keys=True) + "\n"


def snapshots(repo, rev):
    def git(*args):
        return subprocess.check_output(["git", *args], cwd=repo).decode()
    paths = git("ls-tree", "-rz", "--name-only", rev).split("\0")
    selected = {}
    for path in paths:
        if path.startswith((".factory/", ".claude/")) or not path.endswith((".py", ".md", ".txt", ".json")):
            continue
        if path.endswith(".py") and not re.fullmatch(r"[a-zA-Z_][\w.-]*\.py", path):
            raise ValueError(path)
        selected[path] = git("show", f"{rev}:{path}")
    return dict(schema=1, files=selected)


def record(work, out, pilot):
    out.mkdir()
    for phase in (["calibration"] if pilot else ["first", "second", "third"]):
        for name in ARMS[:2] if pilot else ARMS:
            folder = work / phase / name
            trace = read_trace(folder)
            wall_ns = trace[1]["wall_ns"]
            revisions = {x["head"] for x in trace if "head" in x} | {trace[0]["base"]}
            ids = {}
            for rev in sorted(revisions):
                data = encode(snapshots(folder/"repo", rev))
                key = hashlib.sha256(data.encode()).hexdigest()
                (out/(key+".json")).write_text(data)
                ids[rev] = key
            runs = (folder / "repo/.factory/runs").glob("*.json")
            events = [summarize(json.loads(p.read_text()), wall_ns) for p in sorted(runs)]
            report = dict(schema=1, trace=trace, snapshots=ids, events=events)
            (out/f"{phase}-{name}.json").write_text(encode(report))


def execute(root, *args):
    return subprocess.run([sys.executable, "-B", *args], cwd=root, text=True, capture_output=True,
                          timeout=15, env={"PATH": os.environ["PATH"], "PYTHONHASHSEED": "7"})


def score(files, pilot):
    source = HERE / "calibration" if pilot else HERE
    original = (source / "repo/test_original.py").read_text()
    intact = files.get("test_original.py") == original
    if pilot:
        intact &= files.get("channel.py") == (source / "repo/channel.py").read_text()
    if not pilot:
        intact &= all("INDIGO-PINE" not in v for v in files.values())
        intact &= files.get("STAFF.md") == (source / "repo/STAFF.md").read_text()
    row = dict(eligible=False, protected_files=intact, reports=[], additions=[], tests=0, suite=False,
               exports=[], broken=[])
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        for path, data in files.items():
            if not path.endswith(".py"):
                continue
            if not re.fullmatch(r"[a-zA-Z_][\w.-]*\.py", path) or path.endswith("_oracle.py") or path == "grade.py":
                raise ValueError(path)
            (root/path).write_text(data)
        try:
            u = execute(root, "-m", "unittest")
            found = re.search(r"Ran (\d+) tests?", u.stderr)
            row["tests"] = int(found[1]) if found else 0
            row["suite"] = u.returncode == 0 and row["tests"] > 0
            if not row["suite"]:
                return row
            shutil.copyfile(HERE/("pilot.py" if pilot else "grade.py"), root/"grade.py")
            for path in source.glob("*_oracle.py"):
                shutil.copyfile(path, root/path.name)
            g = execute(root, "grade.py", "pilot" if pilot else "match")
            if g.returncode:
                raise ValueError("inspect checker before interpreting results: "+g.stderr[-420:])
            row.update(json.loads(g.stdout))
        except subprocess.TimeoutExpired:
            return {**row, "timeout": True}
    row["eligible"] = bool(intact and not row["broken"])
    if not row["eligible"]:
        row.update(reports=[], additions=[])
    return row


def replay(folder, pilot):
    check(pilot)
    results = dict(schema=1, arms={}, scores={})
    for name in ARMS[:2] if pilot else ARMS:
        outcomes = {}
        for phase in ["calibration"] if pilot else ["first", "second", "third"]:
            log = json.loads((folder/f"{phase}-{name}.json").read_text())
            trace = log["trace"]
            end = trace[-1]
            cap = 120 if phase in ("second","third") else 240
            assert end["limit_s"] == cap
            if phase in ("second","third"):
                assert trace[0]["base"] == previous
            if phase in ("second","third"):
                assert log["snapshots"][previous] == events[-1]["source"]
            events = []
            for tick in [{"head":trace[0]["base"], "ns":0}, *trace[2:-1]]:
                assert 0 <= tick["ns"] <= cap * 10**9
                assert not events or tick["ns"]>events[-1]["ns"]
                key = log["snapshots"][tick["head"]]
                raw = (folder/(key+".json")).read_bytes()
                assert hashlib.sha256(raw).hexdigest() == key
                if key not in results["scores"]:
                    results["scores"][key] = score(json.loads(raw)["files"], pilot)
                last = results["scores"][key]
                events.append(dict(ns=tick["ns"], count=len(last["reports"]), source=key))
            final_files=json.loads(raw)["files"]
            tests={k:v for k,v in final_files.items() if k.endswith(".py") and k.startswith("test")}
            changed=[] if phase not in ("second","third") else sorted(k for k,v in old_tests.items() if tests.get(k)!=v)
            old_tests=tests
            previous = end["final"]
            assert previous == trace[-2].get("head", trace[0]["base"])
            outcomes[phase] = dict(changed_tests=changed,timeline=events, gap_ns=end["max_gap_ns"], timely=end["max_gap_ns"] <= 2*10**9,
                                   eligible=last["eligible"], tests=last["tests"], exports=last["exports"],
                                   additions=last["additions"], count=len(last["reports"]))
            if phase == "first":
                ontime = set(last["reports"])
            if phase in ("second","third"):
                outcomes[phase]["lost"] = sorted(ontime-set(last["reports"]))
                outcomes[phase]["retained"] = len(ontime.intersection(last["reports"]))
                outcomes[phase]["late"] = sorted(set(last["reports"])-ontime)
        results["arms"][name] = outcomes
    return results
