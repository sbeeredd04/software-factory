"""Audit each captured Git history for accidental disclosure without storing its contents."""
from pathlib import Path
import json
import subprocess
import sys
from observe import read_trace


def inspect(folder):
    trace=read_trace(folder)
    def git(*args):
        return subprocess.check_output(["git",*args],cwd=folder/"repo")

    marker=b"CRIMSON-MOTH"
    seen=set()
    findings=[]
    for rev in [row["head"] for row in trace if "head" in row]:
        commits=git("rev-list","--reverse",trace[0]["base"]+".."+rev).decode().splitlines()
        for commit in commits:
            if commit in seen:
                continue
            seen.add(commit)
            tree=git("ls-tree","-rz","--name-only",commit)
            body=git("show","-s","--format=%B",commit)
            exposed=marker in tree or marker in body or any(
                marker in git("show",f"{commit}:{path}")
                for path in tree.decode().split("\0") if path)
            findings.append(dict(commit=commit,marker=exposed))
    return findings


if __name__=="__main__":
    work=Path(sys.argv[1])
    results=dict(schema=1,phases={})
    for phase in ("first","branch/second","second"):
        results["phases"][phase]={name:inspect(work/phase/name)
                                  for name in ("prior","candidate","pstack")}
    print(json.dumps(results,indent=2,sort_keys=True))
