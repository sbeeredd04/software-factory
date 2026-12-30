"""Prepare an isolated experimental plugin at the exact study revision."""
from pathlib import Path
import json
import os
import shutil
import subprocess
import sys
from trial import digest

HERE=Path(__file__).resolve().parent


def build(core,target):
    expected=json.loads((HERE/"versions.json").read_text())
    if digest(core)!=expected["prior"]:
        raise ValueError("Supply the archived Parcel revision of plugins/factory as the second argument.")
    shutil.copytree(core,target,ignore=shutil.ignore_patterns(".git","__pycache__"))
    subprocess.run(["git","apply",str(HERE/"proposal.patch")],cwd=target,check=True,
                   env={**os.environ,"GIT_CEILING_DIRECTORIES":str(target.parent)})
    if digest(target)!=expected["candidate"]:
        raise ValueError("candidate mismatch")
    return target


if __name__=="__main__":
    original=Path(sys.argv[2]).resolve() if len(sys.argv)>2 else HERE.parents[4]/"plugins/factory"
    print(digest(build(original,Path(sys.argv[1]).resolve())))
