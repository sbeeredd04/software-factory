"""Recreate the experimental plugin in a separate directory. No host is installed."""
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
    shutil.copytree(core,target,ignore=shutil.ignore_patterns(".git","__pycache__"))
    def apply(*args):
        subprocess.run(["git","apply",*args],cwd=target,check=True,
                       env={**os.environ,"GIT_CEILING_DIRECTORIES":str(target.parent)})
    if digest(target)!=expected["prior"]:
        apply("-R",str(HERE/"sequence.patch"))
    if digest(target)!=expected["prior"]:
        raise ValueError("Supply the Press revision of plugins/factory as the second argument.")
    apply(str(HERE/"proposal.patch"))
    if digest(target)!=expected["candidate"]:
        raise ValueError("candidate mismatch")
    return target


if __name__=="__main__":
    path=Path(sys.argv[2]).resolve() if len(sys.argv)>2 else HERE.parents[4]/"plugins/factory"
    print(digest(build(path,Path(sys.argv[1]).resolve())))
