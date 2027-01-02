"""On-demand inventory of project records and Git exposure, without displaying their contents."""

from __future__ import annotations

import os
import re
import subprocess
from pathlib import Path

from factory_cli import intent
from factory_cli.assignment import PORTABLE
from factory_cli.common import LIVE, REPORTS, STATE_DIR, Context
from factory_cli.features import MAP_NAME
from factory_cli.settings import SETTINGS_REL

SKILLS = ".agents/skills/sstack*/SKILL.md"
SHARED = ("installed.json", ".gitignore", "overrides.toml", "authority.toml", MAP_NAME, "intent/", "tickets/")
LOCAL = tuple(f"{STATE_DIR}/{name}" for name in LIVE)


def _group(path: str) -> str | None:
    if path.startswith(f"{STATE_DIR}/"):
        name = path[len(STATE_DIR) + 1:]
        for rel in (*SHARED, *LIVE, *REPORTS):
            if name == rel or (rel.endswith("/") and name.startswith(rel)):
                return f"{STATE_DIR}/{rel}"
        return f"{STATE_DIR}/other"
    if path == SETTINGS_REL:
        return path
    if path.startswith(f"{PORTABLE}/"):
        return f"{PORTABLE}/"
    if re.fullmatch(r"\.agents/skills/sstack(?:-[^/]+)?/SKILL\.md", path):
        return SKILLS
    return None


def _count(root: Path, paths: list[str], files: dict) -> None:
    # ls-files names paths relative to root, even inside a nested project.
    for label, flags in (("indexed", ["--cached"]), ("untracked", ["--others", "--exclude-standard"]),
                         ("ignored", ["--others", "--ignored", "--exclude-standard"])):
        scan = subprocess.run(["git", "--no-optional-locks", "-C", str(root), "ls-files", "-z", *flags, "--", *paths],
                              capture_output=True)
        # Git can skip an unreadable folder with only a warning and a successful exit.
        if scan.returncode or scan.stderr:
            raise OSError("incomplete Git inventory")
        for name in set(os.fsdecode(scan.stdout).split("\0")):
            if group := _group(name):
                counts = files.setdefault(group, {})
                counts[label] = counts.get(label, 0) + 1


def _attention(files: dict, linked: bool) -> list[str]:
    notes = []
    if linked:
        notes.append("Review project records in the shared state root and handoffs in this checkout.")
    if any(files.get(path, {}).get(key) for path in LOCAL for key in ("indexed", "untracked")):
        notes.append("Local runtime files are visible to Git. Check the index and ignore rules before sharing.")
    if any(files.get(f"{STATE_DIR}/{rel}", {}).get("ignored") for rel in SHARED):
        notes.append("Some project records are ignored. A clone may lack setup, decisions or examples.")
    if files.get(SKILLS, {}).get("untracked"):
        notes.append("Review untracked skill entries before starting work. They can block assignment export.")
    if any(files.get(f"{STATE_DIR}/tickets/", {}).get(key) for key in ("indexed", "untracked")):
        notes.append("Tickets can include the original request. Review private details before sharing.")
    if files.get(f"{PORTABLE}/", {}).get("untracked"):
        notes.append("Untracked handoffs stay here. Review the brief and sharing permission before including it.")
    return notes


def inspect(ctx: Context) -> dict:
    result = {"state_root": os.path.relpath(ctx.state, ctx.project), "linked": ctx.lane}
    files: dict = {}
    paths = [PORTABLE, SETTINGS_REL, f":(glob){SKILLS}"]
    try:
        if ctx.lane:
            _count(ctx.state.parent, [STATE_DIR], files)
        else:
            paths.append(STATE_DIR)
        _count(ctx.project, paths, files)
    except OSError:
        return {**result, "git": "unavailable", "files": {},
                "attention": ["Cannot inspect Git visibility. Check the project and shared checkout before sharing."]}
    notes = _attention(files, ctx.lane)
    if f"{STATE_DIR}/intent/" in files or f"{STATE_DIR}/installed.json" in files or ctx.state.is_symlink() or (
        ctx.state / "intent"
    ).is_symlink():
        local = intent.uncommitted_rulings(ctx)
        if local:
            notes.append("An active ruling in the local intent log is missing from this commit. Review it privately before sharing.")
        elif local is None:
            notes.append("Cannot compare the live intent log with this commit. Check both privately before sharing.")
    return {**result, "git": "available", "files": files, "attention": notes}
