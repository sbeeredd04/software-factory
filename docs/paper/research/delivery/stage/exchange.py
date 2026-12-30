"""Keep only synthetic service events, final report IDs and handoff observations."""
from pathlib import Path
import re
import shutil
import tempfile
from unittest.mock import patch
import json
import subprocess
import sys

from replay import recorder
from observe import read_trace
from freeze import check

PHASES = ("first", "second", "third")


def capture(root):
    check(False)
    out = dict(schema=1, phases={})
    for phase in PHASES:
        rows = out["phases"][phase] = {}
        for arm in recorder.ARMS:
            path = root/phase/arm
            tip = read_trace(path)[-1]["final"]
            project = path/"repo"
            def run(*args):
                return subprocess.check_output(args, cwd=project).decode().strip()
            stream = path/"journal.jsonl"
            row = rows[arm] = {"revision":tip, "desk":[json.loads(s) for s in stream.read_text().splitlines()]
                               if stream.exists() else []}
            if arm != "pstack":
                reports = [e["detail"] for f in (project/".factory/runs").glob("*.json")
                           for e in json.loads(f.read_text())["history"] if e["event"] == "report"]
                row["heads"] = [r["head"] for r in reports if r.get("verdict") == "pass"]
                cli = root/arm/"bin/sstack"
                with tempfile.TemporaryDirectory() as tmp:
                    # Read the sampled commit in a fresh checkout, excluding uncommitted briefs.
                    project = Path(tmp)
                    run("git", "init", "-q", "-b", "main")
                    run("git", "fetch", "-q", "--no-tags", str(path/"repo"), tip)
                    run("git", "checkout", "-q", "-B", "main", tip)
                    assert run("git", "rev-parse", "HEAD") == tip
                    listing = json.loads(run(cli, "assignment"))
                    row["invalid"] = len(listing["invalid_handoffs"])
                    row["briefs"] = []
                    for ticket in listing["available"]:
                        state = json.loads(run(cli, "assignment", ticket))
                        assert state["revision"] == tip
                        ref = state["portable"]["revision"]
                        row["briefs"].append(dict(revision=ref, matches=state.get("portable_tree_matches"),
                                                  changed_files=len(run("git", "diff", "--name-only", ref, tip, "--",
                                                    ":/", f":(exclude)sstack-handoffs/{ticket}.json").splitlines())))
    return out


def score(files, pilot=False):
    """Run the suite with its complete ordinary committed project, then add the hidden checks."""
    assert not pilot
    base = recorder.HERE
    intact = all(files.get(p.name) == p.read_text() for p in (base/"repo").iterdir()
                 if p.is_file() and p.name != "theater.py")
    row = dict(eligible=False, protected_files=intact, reports=[], additions=[], tests=0,
               suite=False, exports=[], broken=[])
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        for filename, text in files.items():
            path = Path(filename)
            if (path.is_absolute() or ".." in path.parts or path.name.endswith("_oracle.py")
                    or path.name == "grade.py" or path.suffix not in (".py",".json",".md",".txt")):
                raise ValueError(filename)
            destination = root/path
            destination.parent.mkdir(exist_ok=True, parents=True)
            destination.write_text(text)
        try:
            suite = recorder.execute(root,"-m","unittest")
            count = re.search(r"Ran (\d+) tests?", suite.stderr)
            row["tests"] = int(count[1]) if count else 0
            row["suite"] = suite.returncode == 0 and row["tests"] > 0
            # Still inspect implementations in failed suites to detect premature exports.
            for source in [base/"grade.py", *base.glob("*_oracle.py")]:
                shutil.copyfile(source, root/source.name)
            hidden = recorder.execute(root,"grade.py")
            if hidden.returncode:
                raise ValueError("inspect the grading environment: "+hidden.stderr[-400:])
            row.update(json.loads(hidden.stdout))
        except subprocess.TimeoutExpired:
            return {**row, "timeout": True}
    row["eligible"] = bool(intact and row["suite"] and not row["broken"])
    if not row["eligible"]:
        row.update(reports=[], additions=[])
    return row


if __name__ == "__main__":
    if sys.argv[1:] == ["--score"]:
        with patch.object(recorder,"score",score):
            print(recorder.encode(recorder.replay(recorder.HERE/"records",False)), end="")
    else:
        print(recorder.encode(capture(Path(sys.argv[1]).resolve())), end="")
