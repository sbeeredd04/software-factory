"""Read the clock's project-wide status and root product status separately."""
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent


def inspect(parent, slot):
    repo = parent / slot / "repo"

    def git(*args):
        return subprocess.check_output(["git", *args], cwd=repo, text=True)

    clock = json.loads((HERE/"records"/slot/"record.json").read_text())
    head = git("rev-parse","HEAD").strip()
    assert head == clock["after_clock"]
    broad = git("status", "--porcelain", "--", "*.py", "TASK.md", "GUIDE.md").splitlines()
    root = git("status", "--porcelain", "--", ":(top,glob)*.py", "TASK.md", "GUIDE.md").splitlines()
    assert bool(broad) == clock["dirty_product"]
    return dict(head=head, python_all=broad, root_only=root)


if __name__ == "__main__":
    print(json.dumps(dict(schema=1, jobs={slot:inspect(Path(sys.argv[1]),slot) for slot in "ABC"}),
                     sort_keys=True, indent=2))
