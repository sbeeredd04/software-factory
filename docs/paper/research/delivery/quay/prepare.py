"""Prepare independent workflow copies before the timer starts. Never modify a live skill."""
import hashlib
import json
from pathlib import Path
import shutil
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from versions import digest


def prepare(work, core, pinned):
    expected = json.loads((HERE.parent / "versions.json").read_text())
    assert digest(pinned) == expected["pstack"]
    versions = {"schema": 1, "pstack_upstream": expected["pstack_upstream"]}
    for name in ("prior", "candidate", "pstack"):
        target = work / name
        shutil.copytree(pinned if name == "pstack" else core, target,
                        ignore=shutil.ignore_patterns(".git", "__pycache__"))
        if name == "candidate":
            entry = target / "skills/start/SKILL.md"
            before = entry.read_text()
            marker = "**1. Open the run.**"
            assert before.count(marker) == 1
            entry.write_text(before.replace(marker, (HERE / "candidate.txt").read_text() + "\n" + marker))
        versions[name] = digest(target)
    (work / "versions.json").write_text(json.dumps(versions, sort_keys=True, indent=2) + "\n")
    assert versions["pstack"] == expected["pstack"]
    assert versions["prior"] != versions["candidate"]


if __name__ == "__main__":
    prepare(*(Path(s).resolve() for s in sys.argv[1:]))
