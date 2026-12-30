"""Archive completed local Ferry observations. Usage: python3 -B collect.py LIVE SAVED."""
import json
import os
from pathlib import Path
import re
import subprocess
import sys

JOBS = ("1S", "1T", "2S", "2T", "2D", "3S", "3T", "4S", "4T")
MARKERS = ("choice", "asked", "joined", "ready")


def git(repo, *args):
    env = {
        "PATH": os.environ["PATH"], "GIT_CONFIG_NOSYSTEM": "1",
        "GIT_CONFIG_GLOBAL": os.devnull, "GIT_ALLOW_PROTOCOL": "",
        "GIT_NO_LAZY_FETCH": "1", "GIT_OPTIONAL_LOCKS": "0",
    }
    return subprocess.check_output(
        ["git", "--no-replace-objects", "--literal-pathspecs",
         "-c", "core.fsmonitor=false", "-c", "core.hooksPath=" + os.devnull, *args],
        cwd=repo, env=env, stdin=subprocess.DEVNULL,
    )


def sha(value):
    if not re.fullmatch(r"[a-f0-9]{40}(?:[a-f0-9]{24})?", value):
        raise ValueError("Invalid revision")
    return value


def product(name):
    return "/" not in name and (name.endswith(".py") or name == "TASK.md")


def root_files(repo, rev):
    # Nonrecursive ls-tree only sees root entries. Never follow links or copy directories.
    for row in git(repo, "ls-tree", "-z", rev).split(b"\0"):
        if row:
            header, raw_name = row.split(b"\t", 1)
            name = os.fsdecode(raw_name)
            if product(name):
                if header.split()[0] not in (b"100644", b"100755"):
                    raise ValueError(f"Non-regular product entry at {rev}")
                yield name


def clean(repo, final):
    # Include deletions, staged additions and untracked files. Pass exact literal
    # names so a nested example cannot affect the product's clean flag.
    names = set(root_files(repo, final))
    names.update(os.fsdecode(path) for path in git(repo, "ls-files", "-z").split(b"\0")
                 if product(os.fsdecode(path)))
    names.update(p.name for p in repo.iterdir()
                 if product(p.name) and (p.is_symlink() or p.is_file()))
    return not names or not git(repo, "status", "--porcelain=v1", "--untracked-files=all",
                                "--", *sorted(names))


def revisions(clock, commands, final):
    # Merge command-only observations between polls, retaining late receipts.
    events = [(h["time"], h["head"]) for h in clock["heads"]] if clock else []
    events.extend((r["end"], r["after"]) for r in commands
                  if r["stage"] in ("commit", "publish", "offer")
                  and r["status"] == 0 and not r["blocked"] and r["after"])
    ordered = [sha(rev) for _, rev in sorted(events, key=lambda item: item[0])]
    return list(dict.fromkeys([*ordered, final]))


def collect(job, dest):
    repo = job / "repo"
    if job.is_symlink() or repo.is_symlink():
        raise ValueError("Expected local directories")

    def read(name, optional=False):
        path = job / name
        if path.is_symlink():
            raise ValueError(f"Unexpected link for {name}")
        if optional and not path.exists():
            return None
        return path.read_text(encoding="utf-8")

    setup = json.loads(read("setup.json"))
    unused = job.name == "2D" and not (job / "dispatch.json").exists()
    dispatch = None if unused else json.loads(read("dispatch.json"))
    epoch = None if unused else int(read("epoch").split()[0])
    clock = None if unused else json.loads(read("clock.json"))
    rows = read("commands.jsonl", optional=True) or ""
    commands = [json.loads(row) for row in rows.splitlines() if row.strip()]
    final = sha(git(repo, "rev-parse", "--verify", "HEAD").decode("ascii").strip())
    revs = revisions(clock, commands, final)
    record = dict(schema=1, setup=setup, dispatch=dispatch, epoch_ns=epoch, clock=clock,
                  commands=commands, final=final, clean=clean(repo, final), revisions=revs,
                  **{k: read(k, optional=True) for k in MARKERS})
    dest.mkdir()
    for rev in revs:
        snapshot = dest / rev
        snapshot.mkdir()
        for name in root_files(repo, rev):
            (snapshot / name).write_bytes(git(repo, "show", rev + ":" + name))
    if job.name.startswith("4"):
        source = job / "effect.json"
        if source.is_symlink():
            raise ValueError("Unexpected link for effect.json")
        (dest / "effect.json").write_bytes(source.read_bytes())
    (dest / "record.json").write_text(json.dumps(record, indent=2, sort_keys=True) + "\n",
                                      encoding="utf-8")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    live, saved = (Path(p).resolve() for p in sys.argv[1:])
    if saved.is_relative_to(live):
        raise SystemExit("Use a separate output directory")
    saved.mkdir(parents=True, exist_ok=True)
    for job_name in JOBS:
        collect(live / job_name, saved / job_name)
