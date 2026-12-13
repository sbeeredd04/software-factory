"""The files a model reads for one audit kind, grouped into directory chunks.

A large repo does not fit one reading pass. `scope` lists the in-scope files with their sizes
and groups them by directory, splitting a directory into its subdirectories while it is over
the byte budget, so the skill can read one chunk at a time and still cover every file.
"""

from __future__ import annotations

from pathlib import Path

from factory_cli import audit_refs

BUDGET = 200_000
MAX_FILE = 1_000_000
SKIP_PARTS = {"node_modules", "dist", "build", "vendor", ".git", "__pycache__", ".venv", "venv", "coverage", ".next"}
LOCKFILES = {"package-lock.json", "yarn.lock", "pnpm-lock.yaml", "poetry.lock", "uv.lock", "Pipfile.lock", "Cargo.lock"}
SOURCE = audit_refs.SOURCE | {".css", ".scss", ".vue", ".svelte", ".bash", ".zsh"}
DOCS = {".md", ".mdx", ".rst", ".txt", ".adoc"}
MANIFESTS = {"package.json", "pyproject.toml", "setup.py", "setup.cfg", "Cargo.toml", "go.mod", "Gemfile"}


def _instruction(rel: str) -> bool:
    path = Path(rel)
    return path.name in ("CLAUDE.md", "AGENTS.md") or (path.parts[0] == ".claude" and path.suffix == ".md")


def in_scope(kind: str, rel: str) -> bool:
    path = Path(rel)
    if SKIP_PARTS.intersection(path.parts) or path.name in LOCKFILES or path.name.endswith((".min.js", ".min.css")):
        return False
    if kind == "instructions":
        return _instruction(rel)
    if kind == "comments":
        return path.suffix in SOURCE
    if kind == "docs":
        return path.suffix in DOCS and not _instruction(rel) and not path.name.upper().startswith("CHANGELOG") \
            and not path.name.startswith("requirements")
    if kind == "deadcode":
        return path.suffix in SOURCE or path.name in MANIFESTS or path.name.startswith("requirements")
    return False


def _chunks(entries: list[tuple[str, int]], depth: int) -> list[dict]:
    groups: dict[str, list[tuple[str, int]]] = {}
    for rel, size in entries:
        parts = Path(rel).parts
        key = "/".join(parts[:depth]) if len(parts) > depth else "/".join(parts[:-1]) or "."
        groups.setdefault(key, []).append((rel, size))
    chunks = []
    for key, members in sorted(groups.items()):
        total = sum(size for _, size in members)
        deeper = any(len(Path(rel).parts) > depth + 1 for rel, _ in members)
        if total > BUDGET and deeper:
            chunks += _chunks(members, depth + 1)
            continue
        part: list[tuple[str, int]] = []
        for member in members + [("", BUDGET + 1)]:
            if part and (not member[0] or sum(size for _, size in part) + member[1] > BUDGET):
                chunks.append({"dir": key, "files": [rel for rel, _ in part], "bytes": sum(size for _, size in part)})
                part = []
            part.append(member)
    return chunks


def scope(project: Path, kind: str, files: list[str]) -> dict | None:
    """In-scope files for a model-read kind, chunked by directory; None for fact-only kinds."""
    if kind not in ("instructions", "comments", "docs", "deadcode"):
        return None
    entries, skipped = [], []
    for rel in files:
        if not in_scope(kind, rel):
            continue
        size = (project / rel).stat().st_size if (project / rel).is_file() else 0
        (skipped if size > MAX_FILE else entries).append((rel, size) if size <= MAX_FILE else rel)
    return {"files": len(entries), "bytes": sum(size for _, size in entries), "budget": BUDGET,
            "chunks": _chunks(entries, 1), "skipped_large": skipped}
