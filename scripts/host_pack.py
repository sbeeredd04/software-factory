"""Project skill entries for local Codex and Cursor. No host process or settings writes."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import re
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


def inspect_target(project, entries):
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
    for host in (".agents", ".cursor"):
        for parent in (project / host, project / host / "skills"):
            if parent.is_symlink() or (parent.exists() and not parent.is_dir()):
                raise ValueError("Unsafe or invalid project skill directory.")
    root = project / ".agents/skills"
    missing, conflicts = [], []
    for entry in entries:
        name = entry["name"]
        directory = root / name
        file = directory / "SKILL.md"
        other = project / ".cursor/skills" / name
        if directory.is_symlink() or other.is_symlink() or other.exists():
            conflicts.append(name)
        elif not directory.exists():
            missing.append(entry)
        elif (not directory.is_dir() or file.is_symlink() or not file.is_file()
              or file.read_bytes() != render(entry).encode("utf-8")
              or set(directory.iterdir()) != {file}):
            conflicts.append(name)
    return root, missing, conflicts


def project_pack(project, entries, install):
    root, missing, conflicts = inspect_target(project, entries)
    created = []
    if install and not conflicts:
        for entry in missing:
            directory = root / entry["name"]
            directory.mkdir(parents=True, exist_ok=False)
            with (directory / "SKILL.md").open("x", encoding="utf-8", newline="\n") as file:
                file.write(render(entry))
            created.append(entry["name"])
        _, missing, conflicts = inspect_target(project, entries)
    return {"schema": 1, "ok": not (missing or conflicts), "created": created,
            "missing": [row["name"] for row in missing], "conflicts": conflicts,
            "expected": len(entries), "discovery": "unverified"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("list", "check", "install"))
    parser.add_argument("--project", type=Path, help="explicit target Git root for check and install")
    args = parser.parse_args()
    if args.action != "list" and args.project is None:
        parser.error("supply --project with the target Git root")
    try:
        entries = inventory()
        if args.action == "list":
            out = {"schema": 1, "ok": True, "skills": entries}
        else:
            out = project_pack(args.project, entries, args.action == "install")
    except (FactoryError, KeyError, TypeError, ValueError, OSError) as exc:
        out = {"schema": 1, "ok": False, "error": str(exc)}
    print(json.dumps(out, indent=2, sort_keys=True))
    return 0 if out["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
