"""Restore the exact prior core, then add only the writing guidance for the comparison."""
from pathlib import Path
import json
import os
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from versions import digest


def build(out):
    versions = json.loads((HERE / "versions.json").read_text())
    prior = out / "prior"
    candidate = out / "candidate"
    shutil.copytree(HERE.parents[4] / "plugins/factory", prior, ignore=shutil.ignore_patterns("__pycache__"))
    for key, folder, args in (("prior", prior, ["-R", str(HERE / "release.patch")]),
                               ("candidate", candidate, [str(HERE / "proposal.patch")])):
        if key == "candidate":
            shutil.copytree(prior, folder)
        subprocess.run(["git", "apply", *args], cwd=folder, check=True,
                       env={**os.environ, "GIT_CEILING_DIRECTORIES": str(folder.parent)})
        result = digest(folder)
        if result != versions[key]:
            raise ValueError(f"Use the archived Ledger release for {key}")
        print(key, result)


if __name__ == "__main__":
    build(Path(sys.argv[1]).resolve())
