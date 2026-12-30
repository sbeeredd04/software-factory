"""Synthetic boundary probes. No Git calls, host state or study histories."""
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import candidate as c


def check():
    results = {}
    with TemporaryDirectory() as scratch:
        root = Path(scratch).resolve()
        source = root / "app"
        source.write_bytes(b"work")
        (root / "unlisted").write_bytes(b"ignore")
        (root / "link").symlink_to(source)
        (root / "loop").symlink_to("loop")
        owner = dict(session="trial", host_session="trial", lease_until="2026-12-02T00:00:00Z",
                     worktree=str(root))
        record = dict(branch="factory/task", ticket="task", phase="build", history=[])
        note = dict(criterion="ac", outcome="observed", evidence="check", change="repair")
        log = dict(ticket="task", schema=1, notes=[note])
        # Substitute ordinary scratch files for every state read and existence check.
        virtual = {root / ".factory" / name: root / alias for name, alias in (
            ("runs/task.lock", "owner"), ("runs/task.json", "record"),
            ("cache/progress/task.json", "notes"))}
        raw_read, raw_open, raw_lstat = c.read, os.open, Path.lstat
        exists, linked = Path.exists, Path.is_symlink

        def trial(label, names=("app",), branch=b"factory/task", claim=owner, notes=log,
                  deny=None, unstable=False, prior=None, hidden=False):
            (root / "owner").write_text(json.dumps(claim))
            (root / "record").write_text(json.dumps(record))
            if notes is None:
                (root / "notes").unlink(missing_ok=True)
            else:
                (root / "notes").write_text(json.dumps(notes))
            opened = []
            def audited_open(path, *args, **kwargs):
                if path.name == deny:
                    raise PermissionError
                opened.append(path.name)
                return raw_open(path, *args, **kwargs)

            def lstat(path):
                if unstable and path == source and "app" in opened:
                    source.write_bytes(b"longer")
                return raw_lstat(path)

            def visible(path):
                if hidden and virtual.get(path) == root / "notes":
                    return False
                return exists(virtual.get(path, path))

            with patch.object(c.subprocess, "check_output", return_value=branch), \
                 patch.object(c, "read", lambda p, cost: raw_read(virtual.get(p, p), cost)), \
                 patch.object(Path, "exists", visible), patch.object(Path, "lstat", lstat), \
                 patch.object(Path, "is_symlink", lambda p: linked(virtual.get(p, p))), \
                 patch.object(os, "open", audited_open):
                try:
                    now, cost = c.sample(root, names, "ac")
                    outcome = c.predict(now if prior is None else prior, now)[1]
                    results[label] = dict(outcome=outcome, opened=opened, **cost)
                    return now
                except Exception as exc:
                    results[label] = dict(outcome="raised " + type(exc).__name__, opened=opened)

        baseline = trial("clean")
        trial("missing", ("missing",), prior=baseline)
        trial("unreadable", deny="app")
        trial("symlink", ("link",))
        trial("loop", ("loop",))
        os.link(source, root / "hard")
        trial("hardlink", ("hard",))
        (root / "hard").unlink()
        trial("traversal", ("../app",))
        trial("hidden_name", (".env",))
        trial("unsafe_branch", branch=b"main")
        trial("wrong_claim", claim=dict(owner, host_session="other"))
        trial("expired_claim", claim=dict(owner, lease_until=c.NOW))
        trial("malformed_expiry", claim=dict(owner, lease_until="invalid"))
        trial("wrong_notes", notes=dict(log, ticket="other"))
        trial("unreadable_notes", deny="notes")
        trial("incomplete_notes", notes=dict(log, notes=[{"criterion": "ac"}]))
        trial("notes_removed", notes=None, prior=baseline)
        empty = trial("no_notes_yet", notes=None)
        trial("notes_stat_invisible", hidden=True, prior=empty)
        trial("new_note", prior=empty)
        trial("unstable", unstable=True)
        room = c.CAP - results["clean"]["bytes"] + len(b"work")
        source.write_bytes(b"x" * room)
        trial("exact_cap")
        source.write_bytes(b"x" * (room + 1))
        trial("over_cap")
        trial("oversize_notes", notes=dict(log, notes=[dict(note, evidence="x" * c.CAP)]))
    return results


if __name__ == "__main__":
    print(json.dumps(check(), sort_keys=True))
