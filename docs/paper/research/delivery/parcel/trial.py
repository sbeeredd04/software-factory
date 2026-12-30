"""Construct the two sstack copies and one pinned control outside the source tree."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from versions import digest


def prepare(work, core, pinned):
    expected = json.loads((HERE.parent/"versions.json").read_text())
    assert digest(pinned) == expected["pstack"]
    versions = dict(schema=1, pstack_upstream=expected["pstack_upstream"])
    for name in ("prior", "pstack", "candidate"):
        tree = work/name
        shutil.copytree(pinned if name=="pstack" else core, tree,
                        ignore=shutil.ignore_patterns(".git","__pycache__"))
        if name=="candidate":
            subprocess.run(["git", "apply", str(HERE/"proposal.patch")], cwd=tree, check=True)
        versions[name] = digest(tree)
    assert versions["prior"]!=versions["candidate"]
    (work/"versions.json").write_text(json.dumps(versions,sort_keys=True,indent=2)+"\n")


if __name__=="__main__":
    prepare(*(Path(a).resolve() for a in sys.argv[1:]))
