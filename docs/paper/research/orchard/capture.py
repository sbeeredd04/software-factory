"""Save local observations and submitted sources after the clocks close."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent


def save(path, obj):
    path.write_text(json.dumps(obj, sort_keys=True, indent=2) + "\n")


def capture(parent, arm, origin):
    job = parent / arm["slot"]
    repo = job / "repo"
    target = HERE / "records" / arm["slot"]
    data = json.loads((job / "clock.json").read_text())
    assert data["limit"] == 240
    target.mkdir(parents=True)
    data["dispatch_offset"] = round((int((job / "epoch").read_text().split()[0]) - origin) / 1e9, 6)
    data["base"] = arm["head"]
    data["commands"] = [json.loads(row) for row in (job / "commands.jsonl").read_text().splitlines()]
    data["events"] = []
    ticket = repo / ".factory/runs/stock.json"
    if ticket.exists():
        for event in json.loads(ticket.read_text())["history"]:
            if event["event"] in ("verdict", "report"):
                detail = event["detail"]
                data["events"].append(dict(event=event["event"], head=detail.get("head"), verdict=detail.get("verdict")))

    def git(*args):
        return subprocess.check_output(["git", *args], cwd=repo)

    data["after_clock"] = git("rev-parse", "HEAD").decode().strip()
    data["dirty_product"] = bool(git("status", "--porcelain", "--", "*.py", "TASK.md", "GUIDE.md"))
    assert data["heads"][0]["head"] == arm["head"]
    snapshots = {row["head"] for row in data["heads"]}
    for row in data["commands"]:
        if row["in_budget"]:
            snapshots.update(x for x in (row["before"], row["after"]) if x)
    data["snapshots"] = {}
    for sha in sorted(snapshots):
        folder = target / sha
        folder.mkdir()
        names = git("ls-tree", "--name-only", "-z", sha).decode().strip("\0").split("\0")
        changed = git("diff", "--name-only", "-z", arm["head"], sha).decode().split("\0")
        digest = {}
        for name in names:
            if name.endswith(".py") or name in ("GUIDE.md", "TASK.md"):
                assert Path(name).name == name
                body = git("show", sha + ":" + name)
                digest[name] = hashlib.sha256(body).hexdigest()
                (folder / name).write_bytes(body)
        data["snapshots"][sha] = dict(digests=digest, changed=[name for name in changed if name])
    save(target / "record.json", data)


if __name__ == "__main__":
    parent = Path(sys.argv[1]).resolve()
    arms = json.loads((HERE / "arms.json").read_text())["jobs"]
    origin = int((parent / arms[0]["slot"] / "epoch").read_text().split()[0])
    for arm in arms:
        capture(parent, arm, origin)
