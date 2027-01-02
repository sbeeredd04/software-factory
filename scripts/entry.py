"""Manage the shared sstack entry for this user, leaving projects and host settings alone."""
from __future__ import annotations

import argparse
from contextlib import ExitStack
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "docs/hosts/personal/SKILL.md"
TARGETS = {"claude": ".claude/skills/sstack/SKILL.md", "agents": ".agents/skills/sstack/SKILL.md",
           "runtime": ".local/share/sstack/entry"}
RECEIPT = ".local/share/sstack/entry.json"
SHADOWS = {"cursor": ".cursor/skills/sstack", "command": ".claude/commands/sstack.md"}


def safe_path(home, relative):
    path = home / relative
    for parent in reversed(path.relative_to(home).parents):
        folder = home / parent
        if folder.is_symlink() or (folder.exists() and not folder.is_dir()):
            raise ValueError("Unsafe parent")
    return path


def inspect(key, path, body):
    if key == "runtime" and path.is_symlink():
        return "matched" if path.resolve(strict=True) == ROOT else "conflicts"
    if path.is_symlink():
        return "conflicts"
    if not path.exists():
        if key in ("claude", "agents") and path.parent.exists():
            return "conflicts"
        return "missing"
    if key in SHADOWS or key == "runtime":
        return "conflicts"
    if path.is_file() and set(path.parent.iterdir()) == {path} and path.read_bytes() == body:
        return "matched"
    return "conflicts"


def receipt_bytes(owned, body):
    state = {"schema": 1, "owned": owned, "sha256": hashlib.sha256(body).hexdigest()}
    return (json.dumps(state, sort_keys=True) + "\n").encode()


def create(home, owned, body):
    # An exclusive receipt comes first. Undo only paths this attempt created.
    with ExitStack() as undo:
        for key in ["receipt", *owned]:
            path = safe_path(home, RECEIPT if key == "receipt" else TARGETS[key])
            for parent in reversed(path.relative_to(home).parents):
                folder = home / parent
                if not folder.exists():
                    folder.mkdir()
                    undo.callback(folder.rmdir)
            if key == "runtime":
                path.symlink_to(os.path.relpath(ROOT, path.parent.resolve()), target_is_directory=True)
                undo.callback(path.unlink)
            else:
                with path.open("xb") as stream:
                    undo.callback(path.unlink)
                    stream.write(receipt_bytes(owned, body) if key == "receipt" else body)
        undo.pop_all()


def remove(home, owned):
    # Preserve bytes, modes and link targets if a later rename is refused.
    backups = []
    with ExitStack() as undo:
        for key in [*owned, "receipt"]:
            path = safe_path(home, RECEIPT if key == "receipt" else TARGETS[key])
            parent = path.parent.parent if key in ("agents", "claude") else path.parent
            folder = Path(tempfile.mkdtemp(prefix=".sstack-", dir=parent))
            undo.callback(folder.rmdir)
            backup = path.rename(folder / "saved")
            undo.callback(backup.rename, path)
            backups.append(backup)
        undo.pop_all()
    for backup in backups:
        backup.unlink()
        backup.parent.rmdir()
    for key in owned:
        if key != "runtime":
            (home / TARGETS[key]).parent.rmdir()


def entry(action):
    home = Path.home()
    if not home.is_absolute() or not home.is_dir() or SKILL.resolve(strict=True) != SKILL:
        raise ValueError("Invalid root")
    body = SKILL.read_bytes()
    if not body.startswith(b"---\nname: sstack\n"):
        raise ValueError("Invalid skill")
    result = {"schema": 1, "action": action, "discovery": "unverified", "matched": [], "missing": [],
              "conflicts": [], "created": [], "removed": []}
    for key, relative in {**TARGETS, **SHADOWS}.items():
        try:
            outcome = inspect(key, safe_path(home, relative), body)
        except (OSError, RuntimeError, ValueError):
            outcome = "conflicts"
        if key in TARGETS or outcome == "conflicts":
            result[outcome].append(key)
    receipt = safe_path(home, RECEIPT)
    owned = []
    if receipt.is_symlink() or receipt.exists():
        if receipt.is_symlink() or not receipt.is_file():
            raise ValueError("Unsafe receipt")
        saved = receipt.read_bytes()
        doc = json.loads(saved)
        owned = doc.get("owned") if isinstance(doc, dict) else None
        if (not isinstance(owned, list) or not owned or owned != [k for k in TARGETS if k in owned]
                or saved != receipt_bytes(owned, body)):
            result["conflicts"].append("receipt")
    if result["conflicts"] or (owned and result["missing"]):
        result["ok"] = False
        return result
    if action == "install" and result["missing"]:
        owned = result["missing"]
        create(home, owned, body)
        result["created"], result["missing"] = owned, []
    if action == "remove" and owned:
        remove(home, owned)
        result["removed"] = owned
        result["matched"] = [k for k in result["matched"] if k not in owned]
    result["ok"] = action != "check" or not result["missing"]
    return result


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, prog="entry.py",
        epilog="Uses ~/.claude/skills, ~/.agents/skills and ~/.local/share/sstack. "
               "Run from a trusted checkout with no other writer. Host discovery remains unverified.",
    )
    parser.add_argument("action", nargs="?", choices=("plan", "install", "check", "remove"), default="plan",
                        help="plan (default) inspects without writes, install adds missing entries, check requires "
                             "an exact match, remove deletes only unchanged entries created by this installation")
    args = parser.parse_args()
    try:
        result = entry(args.action)
    except (OSError, ValueError, RuntimeError):
        result = {"schema": 1, "ok": False, "error": "Check the trusted release, home directory and entry receipt."}
    print(json.dumps(result, sort_keys=True, indent=2))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
