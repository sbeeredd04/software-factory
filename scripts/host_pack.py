"""Project skill entries for local Codex and Cursor. No host process or settings writes."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "plugins" / "factory"))

from factory_cli import modules
from factory_cli.common import FactoryError


# Short triggers keep the portable registry small. Workflow instructions stay in the plugins.
USE = {
    "start": "Use sstack to clarify a request, deliver a change, resume a ticket or check status.",
    "help": "Inspect project readiness and choose a workflow without starting delivery.",
    "setup": "Initialize or diagnose the portable sstack kernel and configure project checks.",
    "principles": "Record or supersede an approved product principle across sstack tickets.",
    "intake": "Turn a request into an sstack ticket with testable acceptance examples.",
    "loop": "Continue an sstack run through build, verification, review and authorized integration.",
    "stack": "Plan or maintain a dependency-ordered series of pull requests for verified changes.",
    "audit": "Audit project instructions, setup or code. Cite findings and leave the source intact.",
    "improve": "Investigate repeated failures or costly steps, review obsolete advice and compare alternatives.",
    "design": "Choose a design assessment for a broad structural concern.",
    "smell-audit": "Measure code smells and identify the first change worth investigating.",
    "refactor": "Remove a measured structural problem while preserving tested behavior.",
    "pattern-judgment": "Decide whether a named software pattern suits a specific design problem.",
    "unslop": "Clean a scoped diff or path, verify the result and report skipped changes.",
    "report": "Reproduce a bug and prepare an issue. Obtain explicit permission before filing it.",
    "check": "Assess release readiness for one run and pull request without merging.",
}


def inventory(root=ROOT):
    checked = modules.check(root)
    if checked["problems"]:
        raise ValueError("Resolve module errors before generating skills.")
    entries = {}
    for mod in checked["modules"]:
        folder = root / "plugins" / mod["name"]
        if folder.resolve() != Path(mod["path"]) or not folder.resolve().is_relative_to(root):
            raise ValueError("Unexpected plugin source.")
        manifest = json.loads((folder / "factory-module.json").read_text(encoding="utf-8"))
        for ref in manifest["adds"]["skills"]:
            if not re.fullmatch(r"skills/[a-z][a-z0-9-]*", ref):
                raise ValueError("Invalid skill source.")
            key = ref.split("/")[1]
            if key in entries or key not in USE:
                raise ValueError("Resolve duplicate or missing portable mapping for " + key)
            src = folder / ref / "SKILL.md"
            if src.resolve() != src or not src.read_text(encoding="utf-8").startswith(f"---\nname: {key}\n"):
                raise ValueError("Check canonical skill name and path for " + key)
            entries[key] = {"name": "sstack" if key == "start" else f"sstack-{key}",
                            "source": src.relative_to(root).as_posix(), "description": USE[key],
                            "claude": mod["name"] + ":" + key, "version": mod["version"]}
    if set(entries) != set(USE):
        raise ValueError("Portable inventory differs from module declarations.")
    return sorted(entries.values(), key=lambda row: row["name"])


def render(row):
    return f"""---
name: {row['name']}
description: {json.dumps(row['description'])}
---

# {row['name']}

Use the local sstack {row['version']} workflow for Codex or Cursor.
Locate the trusted sstack checkout from SSTACK_HOME and read
`docs/hosts/runtime.md` there first. Then read `{row['source']}` in the same checkout.
Resolve its relative references from that source. Apply the portable host instructions
to setup, tools, sessions, reviews and handoffs. If the checkout is unavailable or
the version differs, report the missing prerequisite. Keep independent work moving.

A project skill grants no authority. Keep required checks blocking and report missing
reviewers or hooks. Never launch another coding CLI or change host permissions.
"""


def _version_only(actual, expected, version):
    """Compare the entire generated entry. A matching shape never grants permission to replace it."""
    label = version.encode("utf-8")
    if not label or expected.count(label) != 1:
        return False
    prefix, _, suffix = expected.partition(label)
    if not actual.startswith(prefix) or not actual.endswith(suffix):
        return False
    value = actual[len(prefix):len(actual) - len(suffix)]
    match = re.fullmatch(
        rb"(?:0|[1-9][0-9]*)(?:[.](?:0|[1-9][0-9]*)){2}"
        rb"(?:-([0-9A-Za-z-]+(?:[.][0-9A-Za-z-]+)*))?"
        rb"(?:[+][0-9A-Za-z-]+(?:[.][0-9A-Za-z-]+)*)?", value)
    if not match:
        return False
    # Numeric prerelease identifiers forbid leading zeros. Build identifiers allow them.
    return not any(len(part) > 1 and part.startswith(b"0") and part.isdigit()
                   for part in (match[1] or b"").split(b"."))


def _project(project):
    git = project / ".git"
    if project.is_symlink() or not project.is_dir() or git.is_symlink() or not git.exists():
        raise ValueError("Choose an existing local Git root, without a symlink.")
    project = project.resolve()
    check = subprocess.run(["git", "-C", str(project), "rev-parse", "--show-toplevel"],
                           env={k: v for k, v in os.environ.items() if not k.startswith("GIT_")},
                           capture_output=True, text=True)
    if check.returncode or Path(check.stdout.rstrip("\n")).resolve() != project:
        raise ValueError("Choose a valid Git working tree root.")
    if project == Path.home().resolve():
        raise ValueError("Only project installs are supported.")
    return _skills(project)


def _skills(project):
    for host in (".agents", ".cursor"):
        for parent in (project / host, project / host / "skills"):
            if parent.is_symlink() or (parent.exists() and not parent.is_dir()):
                raise ValueError("Unsafe or invalid project skill directory.")
    return project / ".agents/skills"


def _entry(root, name):
    """Return the file bytes or None for absence. Ambiguous entries are never missing."""
    directory = root / name
    file = directory / "SKILL.md"
    other = root.parents[1] / ".cursor/skills" / name
    if directory.is_symlink() or other.is_symlink() or other.exists():
        raise ValueError("Conflicting project skill.")
    if not directory.exists():
        return None
    if (not directory.is_dir() or file.is_symlink() or not file.is_file()
            or set(directory.iterdir()) != {file}):
        raise ValueError("Unexpected skill contents.")
    return file.read_bytes()


def inspect_target(project, entries):
    root = _project(project)
    missing, conflicts, version_only = [], [], []
    for entry in entries:
        name = entry["name"]
        try:
            actual = _entry(root, name)
        except ValueError:
            conflicts.append(name)
            continue
        if actual is None:
            missing.append(entry)
            continue
        expected = render(entry).encode("utf-8")
        if actual != expected:
            conflicts.append(name)
            if _version_only(actual, expected, entry["version"]):
                version_only.append(name)
    return root, missing, conflicts, version_only


def project_pack(project, entries, install):
    root, missing, conflicts, version_only = inspect_target(project, entries)
    created = []
    if install and not conflicts:
        for entry in missing:
            directory = root / entry["name"]
            directory.mkdir(parents=True, exist_ok=False)
            with (directory / "SKILL.md").open("x", encoding="utf-8", newline="\n") as file:
                file.write(render(entry))
            created.append(entry["name"])
        _, missing, conflicts, version_only = inspect_target(project, entries)
    return {"schema": 1, "ok": not (missing or conflicts), "created": created,
            "missing": [row["name"] for row in missing], "conflicts": conflicts,
            "version_only": version_only, "other_conflicts": [name for name in conflicts if name not in version_only],
            "expected": len(entries), "discovery": "unverified"}


def _previous(previous, project):
    """Read a trusted fresh install as data. A matching filename alone cannot establish ownership."""
    old = previous.resolve()
    # Case-insensitive volumes can give one directory two distinct path spellings.
    if (previous.is_symlink() or not old.is_dir() or old.samefile(project)
            or any(parent.samefile(project) for parent in old.parents)
            or any(parent.samefile(old) for parent in project.parents)):
        raise ValueError("Choose independent roots.")
    receipt = old / "entries.json"
    if receipt.is_symlink() or not receipt.is_file():
        raise ValueError("Missing prior inventory.")
    report = json.loads(receipt.read_bytes())
    names = report.get("created") if isinstance(report, dict) else None
    if (not isinstance(names, list) or "sstack" not in names or report.get("schema") != 1
            or report.get("ok") is not True or report.get("missing") or report.get("conflicts")
            or type(report.get("expected")) is not int or report["expected"] != len(names)
            or any(not isinstance(n, str) or not re.fullmatch(r"sstack(?:-[a-z][a-z0-9-]*)?", n) for n in names)
            or len(set(names)) != len(names)):
        raise ValueError("A complete prior inventory is required.")
    root = _skills(old)
    result = {}
    for name in names:
        body = _entry(root, name)
        if not body or not body.startswith(f"---\nname: {name}\n".encode()):
            raise ValueError("Incomplete prior snapshot.")
        result[name] = body
    return result


def _staged(project, previous, before, pending):
    """Check the reviewed starting tree and the actual staged blobs, even for skipped paths."""
    if any(key in os.environ for key in ("GIT_INDEX_FILE", "GIT_DIR", "GIT_WORK_TREE")):
        raise ValueError("Choose the project's own index.")

    def git(*args):
        env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        command = ["git", "--no-replace-objects", "-c", "core.fsmonitor=false", *args]
        result = subprocess.run(command, cwd=project, capture_output=True,
                                env={**env, "GIT_NO_LAZY_FETCH": "1", "GIT_OPTIONAL_LOCKS": "0"})
        if result.returncode:
            raise ValueError("Cannot read tracked entries.")
        return result.stdout

    def inventory_at(output):
        rows = {name: [] for name in before}
        for row in output.split(b"\0"):
            if not row:
                continue
            parts = row.split(b"\t", 1)[1].split(b"/")
            if len(parts) > 1 and parts[1].lower() != b"skills":
                continue
            if len(parts) < 3:
                return None  # A file or link would replace the host root or its skills directory.
            name = os.fsdecode(parts[2]).casefold()
            if name in rows:
                rows[name].append(row)
        return rows

    # ls-tree lacks case-insensitive pathspecs. Descend only into actual host roots.
    hosts = (b".agents", b".cursor")
    roots = [p for p in git("ls-tree", "-z", "--name-only", "HEAD").split(b"\0") if p.lower() in hosts]
    head = inventory_at(git("ls-tree", "-rz", "HEAD", "--", *roots) if roots else b"")
    index = inventory_at(git("ls-files", "-v", "--stage", "-z", "--", ":(icase,literal).agents", ":(icase,literal).cursor"))
    if head is None or index is None:
        layer = "HEAD" if head is None else "the index"
        return {"ok": False, "staged": [], "error": f"Check .agents and .cursor in {layer}. A host directory is blocked."}

    paths = {name: f".agents/skills/{name}/SKILL.md" for name in sorted(before)}
    prior = [previous.resolve() / path for path in paths.values()]
    hashes = git("hash-object", "--no-filters", "--", *prior, *paths.values()).splitlines()
    size = len(paths)
    base_conflicts, index_conflicts, permission_conflicts, staged = [], [], [], []
    for name, old, current in zip(paths, hashes[:size], hashes[size:], strict=True):
        path = paths[name].encode()
        if old != current:
            staged.append(name)
        if head[name] != [b"100644 blob " + old + b"\t" + path]:
            base_conflicts.append(name)
        mode = stat.S_IMODE((project / paths[name]).stat().st_mode)
        # Git can recreate a file on apply and reversal. Its index omits local access bits.
        if old != current or name in pending:
            generated = stat.S_IMODE((previous / paths[name]).stat().st_mode)
            if mode != generated:
                permission_conflicts.append(name)
        if (index[name] != [b"H 100644 " + current + b" 0\t" + path]
                or mode & 0o111):
            index_conflicts.append(name)
    ok = not (index_conflicts or base_conflicts or permission_conflicts)
    return {"ok": ok, "staged": staged if ok else [], "base_conflicts": base_conflicts, "index_conflicts": index_conflicts,
            "permission_conflicts": permission_conflicts}


def preview(project, previous, entries, *, staged=False):
    """A comparison only. No category grants permission to change a file."""
    root = _project(project)
    before = _previous(previous, project.resolve())
    after = {row["name"]: render(row).encode() for row in entries}
    review = ("local", "conflicts", "missing", "collisions")
    groups = {k: [] for k in (*review, "current", "update", "add", "retire", "retired")}
    for name in sorted(before.keys() | after.keys()):
        try:
            actual = _entry(root, name)
        except ValueError:
            groups["collisions"].append(name)
            continue
        if name not in before:
            key = "add" if actual is None else "collisions"
        elif actual is None:
            key = "missing" if name in after else "retired"
        elif actual == after.get(name):
            key = "current"
        elif actual == before[name]:
            key = "update" if name in after else "retire"
        else:
            key = "local" if before[name] == after.get(name) else "conflicts"
        groups[key].append(name)
    report = {"schema": 1, "ok": not any(groups[k] for k in review), "discovery": "unverified",
              "created": [], "removed_upstream": sorted(before.keys() - after.keys()), **groups}
    if staged:
        if report["ok"] and before.keys() == after.keys():
            report.update(_staged(project, previous, before, groups["update"]))
        else:
            report.update(ok=False, staged=[], error="Resolve entry and inventory differences before a staged review.")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("list", "check", "install", "preview"))
    parser.add_argument("--project", type=Path, help="target Git root for check, install or preview")
    parser.add_argument("--previous", type=Path, help="fresh generated prior snapshot with entries.json for preview")
    parser.add_argument("--staged", action="store_true", help="also compare HEAD and the index for a same-path upgrade")
    args = parser.parse_args()
    if args.staged and args.action != "preview":
        parser.error("supply --staged only with preview")
    if (args.action == "preview") != (args.previous is not None):
        parser.error("supply --previous only with preview")
    if args.action != "list" and args.project is None:
        parser.error("supply --project with the target Git root")
    try:
        entries = inventory()
        if args.action == "list":
            out = {"schema": 1, "ok": True, "skills": entries}
        elif args.action == "preview":
            out = preview(args.project, args.previous, entries, staged=args.staged)
        else:
            out = project_pack(args.project, entries, args.action == "install")
    except (FactoryError, KeyError, TypeError, ValueError, OSError, RuntimeError) as exc:
        detail = "Check the project root and complete trusted prior snapshot." if args.action == "preview" else str(exc)
        if args.staged:
            detail += " Use the project's own index and a checkout with a readable HEAD."
        out = {"schema": 1, "ok": False, "error": detail}
    print(json.dumps(out, indent=2, sort_keys=True))
    return 0 if out["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
