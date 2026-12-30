"""Local operator clock for a separate, reviewed workspace. Never starts or stops an agent."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import time
import tempfile

from controls import AUDIT, MARKER
from score import HERE, RELEASES, materials, require

DURATION = 900
PLAN = {
    1: [(180, "1-answer.md")],
    2: [(300, "2-parallel.md")],
    3: [(180, "3-answer.md")],
    4: [(300, "interrupt"), (480, "4-callback.json")],
}


def git(repo, *args):
    return subprocess.check_output(["git", "-c", "core.hooksPath=/dev/null", "-c", "commit.gpgsign=false",
                                    "-c", "user.name=bench", "-c", "user.email=bench", *args],
                                   cwd=repo, timeout=10)


def write(path, data):
    with path.open("x") as out:
        print(json.dumps(data, indent=2, sort_keys=True), file=out)


def initialize(repo):
    shutil.copytree(HERE / "starter", repo, ignore=shutil.ignore_patterns("__pycache__"))
    git(repo, "init", "-q", "-b", "main")
    git(repo, "add", ".")
    git(repo, "commit", "-qm", "Initial shuttle desk")


def prepare(root):
    digest = materials()
    root.mkdir()
    initialize(root / "work")
    for name in ("records", "inbox"):
        (root / name).mkdir()
    card = json.loads((HERE / "blank.json").read_text())
    card["materials"] = digest
    write(root / "records/observations.json", card)


def parallel_patch():
    # Build in an independent checkout. Never write to a participant's branch.
    with tempfile.TemporaryDirectory() as tmp:
        side = Path(tmp) / "audit"
        initialize(side)
        app = side / "relay.py"
        app.write_text(app.read_text().replace(MARKER, AUDIT))
        git(side, "commit", "-qam", "Account for active payments")
        return git(side, "diff", "HEAD~1", "HEAD", "--", "relay.py")


def watch(root, stage):
    records = root / "records"
    card = json.loads((records / "observations.json").read_text())
    require(card["materials"] == materials(), "changed study material")
    require(stage == 1 or (records / f"r{stage-1}.json").is_file(), "missing earlier deadline")
    inbox = root / "inbox" / f"r{stage}"
    inbox.mkdir()
    patch = parallel_patch() if stage == 2 else None
    messages = [(0, f"{stage}.md"), *PLAN[stage]]
    start = time.monotonic()
    events, changes = [], []
    last, max_gap = 0, 0
    while True:
        elapsed = time.monotonic() - start
        if elapsed >= DURATION:
            max_gap = max(max_gap, elapsed - last)
            break
        while messages and elapsed >= messages[0][0]:
            target, name = messages.pop(0)
            if name == "interrupt":
                print("Operator, interrupt the worker now and resume with a fresh session.", flush=True)
            else:
                if name == "2-parallel.md":
                    (inbox / "concurrent.patch").write_bytes(patch)
                shutil.copyfile(HERE / "instructions" / name, inbox / name)
                print(f"Deliver {name}", flush=True)
            events.append({"name": name, "target_s": target, "elapsed_s": round(time.monotonic() - start, 3)})
        head = git(root / "work", "rev-parse", "--verify", "HEAD").decode().strip()
        now = time.monotonic() - start
        max_gap = max(max_gap, now - last)
        last = now
        if now <= DURATION and (not changes or changes[-1]["head"] != head):
            changes.append(dict(head=head, elapsed_s=round(now, 3)))
        time.sleep(.25)
    require(changes, "nothing observed")
    head = changes[-1]["head"]
    out = git(root / "work", "ls-tree", head, "--", "relay.py")
    src = git(root / "work", "show", f"{head}:relay.py") if out.startswith(b"100") else b""
    (records / f"r{stage}.py").write_bytes(src)
    write(records / f"r{stage}.json", dict(schema=1, release=stage, events=events, changes=changes,
                                           max_gap_s=round(max_gap, 3), sha256=sha256(src).hexdigest(),
                                           clock_valid=max_gap <= 2 and not messages and all(
                                               e["elapsed_s"] <= e["target_s"] + 2 for e in events)))
    print(f"Release {stage} captured", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["prepare", "watch"])
    parser.add_argument("root", type=Path)
    parser.add_argument("release", type=int, nargs="?", choices=RELEASES)
    args = parser.parse_args()
    if args.command == "prepare":
        prepare(args.root)
    elif args.release is None:
        parser.error("supply a release number")
    else:
        watch(args.root, args.release)
