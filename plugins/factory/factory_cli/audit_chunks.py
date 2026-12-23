"""Per-chunk drafts for hybrid audits, so each scope chunk can be read and judged by its own agent.

`audit next KIND --chunk N` names chunk N's files, the candidates on them and the draft path.
The agent writes .factory/audit/drafts/KIND.chunk-N.json with the Write tool ({covered, findings,
dropped}) and runs `audit save KIND --chunk N`. The kernel refuses only a draft that is not a
JSON object of lists or whose covered entries do not match their files; findings that do not
hold are listed as rejected, and candidates of the chunk left unjudged are named so the agent
can fix them. It stores the chunk as .factory/audit/chunks/KIND.N.json, one file per chunk so
parallel saves do not race, and only the kernel writes there. A repeat save replaces the chunk.
The final `audit save KIND` merges every stored chunk whose commit and file list still match.
"""

from __future__ import annotations

import json
import time
from collections.abc import Callable
from pathlib import Path

from factory_cli import audit_report, audit_verify
from factory_cli.common import Context, FactoryError, now, read_json, shown, write_json

AUDIT_DIR, DRAFTS, CHUNKS = "audit", "drafts", "chunks"
LISTS = ("findings", "dropped", "covered")
SHOWN = 20
POLL = 2.0


def chunk_draft(ctx: Context, kind: str, n: int) -> Path:
    return ctx.state / AUDIT_DIR / DRAFTS / f"{kind}.chunk-{n}.json"


def _state(ctx: Context, kind: str, n: int) -> Path:
    return ctx.state / AUDIT_DIR / CHUNKS / f"{kind}.{n}.json"


def read_doc(path: Path, kind: str) -> dict:
    """A draft as {kind, notes, findings, dropped, covered}; refuses one that is not that shape."""
    try:
        doc = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise FactoryError("invalid_report", f"{path} is not readable JSON: {exc}") from exc
    if not isinstance(doc, dict):
        raise FactoryError("invalid_report", "the report must be a JSON object with a findings list")
    for key in LISTS:
        if not isinstance(doc.setdefault(key, []), list):
            raise FactoryError("invalid_report", f"{key} must be a list")
    return doc


def _number(path: Path, kind: str) -> int | None:
    tail = path.name.removeprefix(f"{kind}.").removesuffix(".json")
    return int(tail) if tail.isdigit() else None


def load(ctx: Context, kind: str, chunks: list[list[str]], commit: str | None) -> tuple[dict[int, dict], list[int]]:
    """Stored chunks that still match the scope and commit, and the numbers of stale ones."""
    folder = ctx.state / AUDIT_DIR / CHUNKS
    good, stale = {}, []
    for path in sorted(folder.glob(f"{kind}.*.json")) if folder.is_dir() else []:
        n = _number(path, kind)
        if n is None:
            continue
        try:
            state = read_json(path)
        except FactoryError:
            stale.append(n)
            continue
        fits = 1 <= n <= len(chunks) and state.get("files") == chunks[n - 1] and state.get("commit") == commit
        if fits:
            good[n] = state
        else:
            stale.append(n)
    return good, sorted(stale)


def merged(doc: dict, states: dict[int, dict]) -> dict:
    """The main draft with every stored chunk's findings, dropped and covered entries added; each
    chunk finding carries its chunk number, so a rejected one names the draft to fix."""
    out = {**doc, **{key: list(doc.get(key) or []) for key in LISTS}}
    for n in sorted(states):
        for key in LISTS:
            items = states[n]["doc"].get(key, [])
            out[key] += [{**item, "chunk": n} if key == "findings" and isinstance(item, dict) else item for item in items]
    return out


def clear(ctx: Context, kind: str) -> None:
    for folder, pattern in ((CHUNKS, f"{kind}.*.json"), (DRAFTS, f"{kind}.chunk-*.json")):
        path = ctx.state / AUDIT_DIR / folder
        for item in path.glob(pattern) if path.is_dir() else []:
            item.unlink(missing_ok=True)


def save_chunk(ctx: Context, kind: str, n: int, source: Path | None, chunks: list[list[str]],
               candidates: list[dict], commit: str | None) -> dict:
    """Check one chunk draft and store it; candidates carry ids and quotes."""
    if not 1 <= n <= len(chunks):
        raise FactoryError("invalid_chunk", f"chunk must be 1 to {len(chunks)}; got {n}")
    files = chunks[n - 1]
    path = chunk_draft(ctx, kind, n) if source is None else source if source.is_absolute() else ctx.project / source
    doc = read_doc(path, kind)
    problems = audit_verify.covered_problems(ctx.project, doc["covered"])
    if problems:
        raise FactoryError("invalid_report", f"covered entries that do not match their files: {'; '.join(problems[:SHOWN])}")
    findings, rejected = audit_report.validate(kind, doc, ctx.project)
    reasons, bad_drops = audit_verify.dropped(doc)
    mine = [c for c in candidates if c["path"] in files]
    kept = {f.get("candidate") or audit_report.candidate_id(f) for f in findings}
    named = {f.get("candidate") or audit_report.candidate_id(f) for f in doc["findings"] if isinstance(f, dict)}
    unjudged = [c["id"] for c in mine if c["id"] not in named and c["id"] not in reasons]
    refused = audit_verify.refused_drops(ctx.project, mine, [c["id"] for c in mine], kept, reasons)
    store = _state(ctx, kind, n)
    store.parent.mkdir(parents=True, exist_ok=True)
    write_json(store, {"kind": kind, "chunk": n, "commit": commit, "files": files, "saved_at": now(), "doc": doc})
    covered = set(audit_verify.covered_paths(doc["covered"]))
    rejected += bad_drops
    return {"kind": kind, "chunk": n, "stored": shown(ctx, store), "files": len(files),
            "uncovered": [rel for rel in files if rel not in covered], "findings": len(findings),
            "rejected": {"count": len(rejected), "items": rejected[:SHOWN]},
            "unjudged": {"count": len(unjudged), "ids": unjudged[:SHOWN]},
            "drops_refused": [{"id": f["id"], "why": f["drop_refused"]} for f in refused[:SHOWN]]}


def wait(ctx: Context, kind: str, scope: Callable[[], tuple[list[list[str]], str | None]], timeout: float,
         poll: float = POLL) -> dict:
    """Block until every chunk of the kind is stored for the current commit, or until timeout.
    One `factory audit wait` call replaces sleep loops and monitors while chunk agents run."""
    start = time.monotonic()
    while True:
        chunks, commit = scope()
        good, stale = load(ctx, kind, chunks, commit)
        missing = [n for n in range(1, len(chunks) + 1) if n not in good]
        waited = round(time.monotonic() - start, 1)
        if not missing:
            return {"kind": kind, "chunks": len(chunks), "stored": sorted(good), "missing": [], "done": True, "waited": waited}
        if waited >= timeout:
            old = f"; stale (save again): {', '.join(map(str, stale))}" if stale else ""
            raise FactoryError("wait_timeout", f"after {waited:g} s, {len(missing)} of {len(chunks)} {kind} chunks are not "
                                               f"stored: {', '.join(map(str, missing[:SHOWN]))}{old}. Run factory audit "
                                               f"wait {kind} again while their agents work")
        time.sleep(min(poll, max(timeout - waited, 0.05)))
