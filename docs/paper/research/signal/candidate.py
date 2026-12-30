"""Research observer for the isolated, single-writer builds in this directory only."""
import hashlib
import json
import os
from pathlib import Path
import stat
import subprocess


CAP = 1024 * 1024
NOW = "2026-12-01T12:00:00Z"


def read(path, cost):
    """Trusted local specimens only. Reject links, missing inputs and unstable reads."""
    if path.resolve(strict=True) != path:
        raise ValueError
    before = path.lstat()
    if not stat.S_ISREG(before.st_mode) or before.st_nlink != 1:
        raise ValueError
    if before.st_size > CAP - cost["bytes"]:
        cost["over"] = True
        raise ValueError
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, "rb", buffering=0) as handle:
        if not os.path.samestat(os.fstat(fd), before):
            raise ValueError
        content = handle.read(before.st_size)
    cost["bytes"] += len(content)
    cost["files"] += 1
    after = path.lstat()
    if (len(content) != before.st_size or not os.path.samestat(before, after)
            or before.st_mtime_ns != after.st_mtime_ns or before.st_ctime_ns != after.st_ctime_ns):
        raise ValueError
    return content


def sample(root, trusted, criterion):
    """Digest only the supplied public fixture files. Keep values in process memory."""
    cost = {"bytes": 0, "files": 0, "over": False}
    try:
        if not trusted or any(Path(name).name != name or name.startswith(".") for name in trusted):
            raise ValueError
        root = root.resolve(strict=True)
        branch = subprocess.check_output(["git", "branch", "--show-current"], cwd=root,
                                         stderr=subprocess.PIPE, timeout=5).strip()
        state = root / ".factory"
        owner = json.loads(read(state / "runs/task.lock", cost))
        record = json.loads(read(state / "runs/task.json", cost))
        if not (branch == b"factory/task" and record["branch"] == "factory/task"
                and record["ticket"] == "task" and record["phase"] == "build"
                and owner["session"] == owner["host_session"] == "trial"
                and owner["lease_until"] > NOW and Path(owner["worktree"]) == root):
            raise ValueError
        notes = state / "cache/progress/task.json"
        evidence = set()
        if notes.exists() or notes.is_symlink():
            log = json.loads(read(notes, cost))
            if log["ticket"] != "task" or log["schema"] != 1:
                raise ValueError
            evidence = {(n["outcome"], n["evidence"], n["change"]) for n in log["notes"]
                        if n["criterion"] == criterion and n["outcome"] in ("observed", "refuted")}
        terminal = [(e["detail"]["job"], e["detail"]["exit_code"]) for e in record["history"]
                    if e["event"] == "job" and e["detail"]["state"] in ("finished", "failed")]
        contents = {name: hashlib.sha256(read(root / name, cost)).digest() for name in trusted}
        return (contents, evidence, terminal, notes.exists()), cost
    except (ValueError, KeyError, TypeError, AttributeError, OSError, subprocess.SubprocessError):
        return None, cost


def predict(previous, current):
    """Classify a pair without changing either the hook or the observed assignment."""
    if previous is None or current is None:
        return None, "unknown"
    files, evidence, terminal, had_notes = previous
    new, reports, receipts, has_notes = current
    if (files.keys() != new.keys() or (had_notes and not has_notes)
            or not evidence <= reports or receipts[:len(terminal)] != terminal):
        return None, "unknown"
    if len(receipts) > len(terminal):
        return True, "receipt"
    if reports != evidence:
        return True, "finding"
    if files != new:
        return True, "content"
    return False, "no_delta"
