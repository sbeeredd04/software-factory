"""`factory audit`: collect facts for a read-only audit, and save the judged report.

`audit collect KIND` reads the repo and prints candidates; it runs no project command (the setup
kind reads the recipe that `factory profile prove` wrote) and writes only the empty
`.factory/audit/drafts/` folder, where the skill writes its draft with a file tool. The mode says
how the skill judges: `facts` (setup, harness) from the facts; `judge` (deadcode) every candidate
one by one; `hybrid` (instructions, comments, docs) every candidate plus a read of the files in
`scope`, chunked by directory, for the `read_for` classes no rule can find; `audit next KIND`
names the next chunk neither the draft nor a stored chunk covers, and `--chunk N` names chunk N.
`audit save KIND --chunk N` checks and stores one chunk draft (audit_chunks), so each chunk can be
read by its own agent. `audit save KIND [--draft F]` merges the stored chunks with the draft. It
keeps the findings that hold and lists the rest in `rejected` with why: a citation that does not
hold (audit_report, audit_cite) or a candidate left unjudged. It refuses the whole save only for a
draft of the wrong shape, covered entries that do not match their files (audit_verify) and, unless
`--partial REASON` is given after at least one whole chunk was read, in-scope files not covered.
The setup and harness kinds come from audit_setup. It stores the report
at `.factory/audit/<kind>.json` with the commit and the sha256 of every file a finding cites.
Saved reports are not tracked: the folder carries its own `.gitignore`. `audit show` lists saved
reports, marks one stale when a cited file changed and incomplete when it was saved partial.
`audit guide KIND` prints the judging rules (audit_guide). Nothing here changes the project's own
files.
"""

from __future__ import annotations

import argparse
import subprocess
from pathlib import Path

from factory_cli import (
    audit_chunks, audit_cite, audit_comments, audit_dead, audit_guide, audit_refs, audit_report, audit_scope, audit_setup,
    audit_verify, config, facts,
)
from factory_cli.common import Context, FactoryError, atomic_write, now, read_json, shown, write_json

KINDS = ("setup", "harness", "instructions", "comments", "docs", "deadcode")
MODES = {"setup": "facts", "harness": "facts", "deadcode": "judge", "instructions": "hybrid", "comments": "hybrid",
         "docs": "hybrid"}
READ_FOR = {
    "comments": ["restates_code", "commented_code", "stale_comment"],
    "docs": ["removed_symbol", "unknown_prop", "wrong_fact"],
    "instructions": ["removed_symbol", "wrong_fact", "contradiction"],
}
SHOWN = 20
WAIT_DEFAULT, MAX_WAIT = 100, 540  # under the Bash tool's default and largest timeouts
AUDIT_DIR = "audit"
DRAFTS = "drafts"


def _kind(kind: str) -> str:
    if kind not in KINDS:
        raise FactoryError("invalid_kind", f"audit kind must be one of {', '.join(KINDS)}; got {kind!r}")
    return kind


def _head(project: Path) -> str | None:
    out = subprocess.run(["git", "-C", str(project), "rev-parse", "HEAD"], capture_output=True, text=True, check=False)
    return out.stdout.strip() or None if out.returncode == 0 else None


def code_is_reason(ctx: Context) -> bool:
    try:
        return config.lookup(config.load(ctx), "audit.code_is_reason") is True
    except FactoryError:
        return False


candidate_id = audit_report.candidate_id


def _body(ctx: Context, kind: str, files: list[str]) -> dict:
    if kind == "setup":
        return audit_setup.setup(ctx, files)
    if kind == "harness":
        return audit_setup.harness(ctx)
    if kind in ("instructions", "docs"):
        return audit_refs.collect(ctx.project, files, instruction=kind == "instructions")
    if kind == "comments":
        return {"findings": audit_comments.collect(ctx.project, files, code_is_reason(ctx))}
    return audit_dead.collect(ctx.project, files)


def _folder(ctx: Context) -> Path:
    """.factory/audit/ with its drafts folder; git ignores both."""
    folder = ctx.state / AUDIT_DIR
    (folder / DRAFTS).mkdir(parents=True, exist_ok=True)
    if not (folder / ".gitignore").is_file():
        atomic_write(folder / ".gitignore", "*\n")
    return folder


def draft_path(ctx: Context, kind: str) -> Path:
    return ctx.state / AUDIT_DIR / DRAFTS / f"{kind}.json"


def collect(ctx: Context, kind: str) -> dict:
    _kind(kind)
    _folder(ctx)
    files = facts.git_files(ctx.project)
    body = _body(ctx, kind, files)
    candidates = body.pop("findings")
    if kind != "harness":
        audit_cite.attach_quotes(ctx.project, candidates)
    for item in candidates:
        item["id"] = candidate_id(item)
    out = {"kind": kind, "commit": _head(ctx.project), "mode": MODES[kind], "draft": shown(ctx, draft_path(ctx, kind)),
           "candidates": candidates}
    if MODES[kind] == "hybrid":
        out["read_for"] = READ_FOR[kind]
        out["scope"] = audit_scope.scope(ctx.project, kind, files)
    return {**out, **body}


def _covered(doc: dict) -> list[str]:
    """The paths of the draft's covered entries, for `audit next`."""
    covered = doc.get("covered", [])
    return audit_verify.covered_paths(covered) if isinstance(covered, list) else []


def _chunks(ctx: Context, kind: str, files: list[str]) -> tuple[list[list[str]], list[str]]:
    """The scope's chunk file lists, and the in-scope files over the size limit that no chunk holds."""
    scope = audit_scope.scope(ctx.project, kind, files) or {"chunks": []}
    return [chunk["files"] for chunk in scope["chunks"]], scope.get("skipped_large", [])


def _unjudged(cands: list[dict], findings: list[dict], rejected: list[dict],
              reasons: dict) -> tuple[list[dict], list[dict]]:
    """Candidates no valid finding or drop covers: kept from the kernel's record when the model's
    finding for it was rejected (marked finding_rejected), else returned as unjudged."""
    kept = {f.get("candidate") or candidate_id(f) for f in findings}
    lost = {r.get("candidate") or candidate_id(r): r["why"] for r in rejected if isinstance(r.get("rule"), str)}
    restored, unjudged, seen = [], [], set()
    for item in cands:
        cid = candidate_id(item)
        if cid in seen or cid in kept or cid in reasons:
            continue
        seen.add(cid)
        fields = {**audit_verify.candidate_fields(item), "id": cid}
        if cid in lost:
            restored.append({**fields, "candidate": cid, "finding_rejected": lost[cid]})
        else:
            unjudged.append({**fields, "why": "not judged: keep it as a finding or drop it with a reason"})
    return restored, unjudged


def _coverage(ctx: Context, kind: str, doc: dict, files: list[str], partial: str | None, stale: list[int]) -> dict:
    """Refuse covered entries that do not match their files and, unless partial, unread in-scope files."""
    problems = audit_verify.covered_problems(ctx.project, doc.get("covered", []))
    if problems:
        more = f" and {len(problems) - SHOWN} more" if len(problems) > SHOWN else ""
        raise FactoryError("invalid_report", f"covered entries that do not match their files: "
                                             f"{'; '.join(problems[:SHOWN])}{more}")
    covered = set(_covered(doc))
    chunks, too_large = _chunks(ctx, kind, files)
    in_scope = [rel for chunk in chunks for rel in chunk]
    uncovered = [rel for rel in in_scope if rel not in covered]
    open_chunks = [n for n, chunk in enumerate(chunks, 1) if any(rel not in covered for rel in chunk)]
    if uncovered and not partial:
        more = f" and {len(uncovered) - SHOWN} more" if len(uncovered) > SHOWN else ""
        old = f"; stored chunks {', '.join(map(str, stale))} are stale (the files changed), save them again" if stale else ""
        raise FactoryError("invalid_report", f"{len(uncovered)} of {len(in_scope)} in-scope files are not in covered: "
                                             f"{', '.join(uncovered[:SHOWN])}{more}. Chunks not fully read: "
                                             f"{', '.join(map(str, open_chunks[:SHOWN]))}{old}. Read them (factory audit "
                                             f"next {kind} --chunk N, then save --chunk N) or save with --partial \"<reason>\"")
    if uncovered and len(open_chunks) == len(chunks):
        raise FactoryError("invalid_report", f"--partial needs at least one whole chunk read: none of the {len(chunks)} "
                                             f"chunks is fully covered. Read a chunk (factory audit next {kind}); "
                                             f"--partial is for stopping part way, never instead of reading")
    out = {"coverage": {"files": len(in_scope), "covered": len(in_scope) - len(uncovered), "uncovered": uncovered,
                        "skipped_large": too_large}}
    if uncovered:
        out["partial"] = partial
    return out


def _judged(ctx: Context, kind: str, doc: dict, findings: list[dict], rejected: list[dict], partial: str | None,
            stale: list[int]) -> tuple[dict, list[dict], list[dict]]:
    """Counts, the findings the kernel adds (restored and refused-drop candidates) and more rejected items."""
    files = facts.git_files(ctx.project)
    cands = _body(ctx, kind, files)["findings"]
    audit_cite.attach_quotes(ctx.project, cands)
    ids = [candidate_id(item) for item in cands]
    reasons, bad_drops = audit_verify.dropped(doc)
    restored, unjudged = _unjudged(cands, findings, rejected, reasons)
    kept = {f.get("candidate") or candidate_id(f) for f in findings}
    refused = audit_verify.refused_drops(ctx.project, cands, ids, kept, reasons)
    judged = {"candidates": len(set(ids)), "kept": len(set(ids) & kept) + len(restored) + len(refused),
              "dropped": len(set(ids) & set(reasons)) - len(refused), "drops_refused": len(refused),
              "unjudged": len(unjudged)}
    if MODES[kind] == "hybrid":
        judged.update(_coverage(ctx, kind, doc, files, partial, stale))
    judged["complete"] = not unjudged and not judged.get("coverage", {}).get("uncovered")
    return judged, restored + refused, bad_drops + unjudged


def _cited(findings: list[dict]) -> list[str]:
    paths = {f["path"] for f in findings if isinstance(f.get("path"), str) and f["path"] != "."}
    paths |= {c["path"] for f in findings for c in f.get("cites", []) if isinstance(c, dict)}
    return sorted(paths)


def _source(ctx: Context, kind: str, source: Path | None, chunked: bool) -> Path | None:
    if source is not None:
        return source if source.is_absolute() else ctx.project / source
    if draft_path(ctx, kind).is_file():
        return draft_path(ctx, kind)
    if chunked:
        return None
    raise FactoryError("invalid_report", f"give --draft .factory/audit/drafts/{kind}.json, or save chunks with --chunk N first")


def _fanned_out(kind: str, count: int, states: dict, stale: list[int], partial: str | None) -> None:
    """With more than one chunk, the report is assembled from stored chunks only: a single draft
    that claims to cover several chunks is refused. --partial needs at least one stored chunk."""
    missing = [n for n in range(1, count + 1) if n not in states]
    if count < 2 or not missing or (partial is not None and len(missing) < count):
        return
    old = f"; stale (save again): {', '.join(map(str, stale))}" if stale else ""
    which = f"chunk {missing[0]} is" if len(missing) == 1 else f"chunks {', '.join(map(str, missing[:SHOWN]))} are"
    raise FactoryError("invalid_report", f"{kind} has {count} chunks and {which} not stored{old}. Run factory audit next {kind}, give each open chunk "
                                         f"to its own agent, which saves it with factory audit save {kind} --chunk N, "
                                         f"then save again; one draft for several chunks is not accepted")


def save(ctx: Context, kind: str, source: Path | None, partial: str | None = None) -> dict:
    _kind(kind)
    if partial is not None and not partial.strip():
        raise FactoryError("invalid_report", "--partial needs a reason")
    commit = _head(ctx.project)
    states, stale = ({}, [])
    if MODES[kind] == "hybrid":
        chunks = _chunks(ctx, kind, facts.git_files(ctx.project))[0]
        states, stale = audit_chunks.load(ctx, kind, chunks, commit)
        _fanned_out(kind, len(chunks), states, stale, partial)
    path = _source(ctx, kind, source, bool(states or stale))
    doc = audit_chunks.read_doc(path, kind) if path else {"kind": kind, "findings": [], "dropped": [], "covered": []}
    doc = audit_chunks.merged(doc, states)
    findings, rejected = audit_report.validate(kind, doc, ctx.project)
    judged, added, more = _judged(ctx, kind, doc, findings, rejected, partial, stale) if MODES[kind] != "facts" else ({}, [], [])
    findings, rejected = findings + added, rejected + more
    report = {"schema": 1, "kind": kind, "commit": commit, "saved_at": now(), "findings": findings,
              "notes": doc.get("notes", ""), **judged, "rejected": rejected, "inputs": facts.hashes(ctx.project, _cited(findings))}
    if MODES[kind] == "hybrid":
        report["chunks"] = {"stored": sorted(states), "stale": stale}
    target = _folder(ctx) / f"{kind}.json"
    write_json(target, report)
    out = {"path": shown(ctx, target), "kind": kind, "findings": len(findings),
           "rejected": {"count": len(rejected), "items": rejected[:SHOWN]}}
    if rejected and partial is None:
        out["kept"] = ("drafts and stored chunks kept: fix each rejected item (one with chunk N in that chunk's "
                       "draft, then save --chunk N; the rest in the main draft) and save again")
    else:
        draft_path(ctx, kind).unlink(missing_ok=True)  # the next audit of this kind starts from chunk 1
        audit_chunks.clear(ctx, kind)
    if judged:
        out["candidates"] = {k: judged[k] for k in ("candidates", "kept", "dropped", "drops_refused", "unjudged")}
        out["complete"] = judged["complete"]
        refused = [f for f in added if "drop_refused" in f]
        if refused:
            out["drops_refused"] = [{"id": f["id"], "why": f["drop_refused"]} for f in refused[:SHOWN]]
    if "coverage" in judged:
        uncovered = judged["coverage"]["uncovered"]
        out["uncovered"] = {"count": len(uncovered), "files": uncovered[:SHOWN]}
        out["skipped_large"] = judged["coverage"]["skipped_large"]
    return out


def _chunk_candidates(ctx: Context, kind: str, files: list[str]) -> list[dict]:
    cands = _body(ctx, kind, facts.git_files(ctx.project))["findings"]
    audit_cite.attach_quotes(ctx.project, cands)
    return [{"id": candidate_id(c), **audit_verify.candidate_fields(c)} for c in cands if c.get("path") in files]


def _final(ctx: Context, kind: str) -> dict | None:
    """The saved report when it is final for HEAD: complete with nothing rejected, so its chunks
    were cleared. A new commit, a partial save or rejected items leave the audit open."""
    path = _folder(ctx) / f"{kind}.json"
    try:
        doc = read_json(path) if path.is_file() else None
    except FactoryError:
        return None
    final = doc and doc.get("commit") == _head(ctx.project) and doc.get("complete") is True and not doc.get("rejected")
    return doc if final else None


def save_chunk(ctx: Context, kind: str, n: int, source: Path | None) -> dict:
    _kind(kind)
    if MODES[kind] != "hybrid":
        raise FactoryError("no_scope", f"audit kind {kind} has no chunks; save it with --draft")
    if _final(ctx, kind):
        raise FactoryError("report_final", f"the {kind} audit for this commit is complete (saved in "
                                           f".factory/audit/{kind}.json); chunk {n} is not needed. A new commit "
                                           f"opens a new audit")
    chunks, _ = _chunks(ctx, kind, facts.git_files(ctx.project))
    files = chunks[n - 1] if 1 <= n <= len(chunks) else []
    return audit_chunks.save_chunk(ctx, kind, n, source, chunks, _chunk_candidates(ctx, kind, files), _head(ctx.project))


def next_chunk(ctx: Context, kind: str, draft: Path | None, chunk: int | None = None) -> dict:
    """The first scope chunk with files neither the draft nor a stored chunk covers, or chunk N;
    done when there is none. Gives the chunk's files, its candidates and its chunk draft path."""
    _kind(kind)
    if MODES[kind] != "hybrid":
        raise FactoryError("no_scope", f"audit kind {kind} has no files to read; judge its candidates")
    source = draft_path(ctx, kind) if draft is None else draft if draft.is_absolute() else ctx.project / draft
    chunks, too_large = _chunks(ctx, kind, facts.git_files(ctx.project))
    states, _ = audit_chunks.load(ctx, kind, chunks, _head(ctx.project))
    doc = audit_chunks.read_doc(source, kind) if source.is_file() else {"covered": []}
    covered = set(_covered(audit_chunks.merged(doc, states)))
    left = [(n, [rel for rel in files if rel not in covered]) for n, files in enumerate(chunks, 1)]
    left = [(n, files) for n, files in left if files]
    out = {"kind": kind, "draft": shown(ctx, source), "chunks": len(chunks), "chunks_left": len(left),
           "chunks_open": [n for n, _ in left], "uncovered": sum(len(files) for _, files in left), "done": not left,
           "skipped_large": too_large}
    if chunk is not None and not 1 <= chunk <= len(chunks):
        raise FactoryError("invalid_chunk", f"chunk must be 1 to {len(chunks)}; got {chunk}")
    pick = (chunk, chunks[chunk - 1]) if chunk is not None else left[0] if left else None
    if pick:
        out["chunk"], out["files"] = pick
        out["chunk_draft"] = shown(ctx, audit_chunks.chunk_draft(ctx, kind, pick[0]))
        out["candidates"] = _chunk_candidates(ctx, kind, pick[1])
    if chunk is None:
        held = {rel for files in chunks for rel in files}
        paths = {c.get("path") for c in _body(ctx, kind, facts.git_files(ctx.project))["findings"]} - held
        out["outside_chunks"] = _chunk_candidates(ctx, kind, sorted(p for p in paths if isinstance(p, str)))
    return out


def wait(ctx: Context, kind: str, timeout: float) -> dict:
    """Block until every chunk of a hybrid kind is stored, or fail after timeout seconds."""
    _kind(kind)
    if MODES[kind] != "hybrid":
        raise FactoryError("no_scope", f"audit kind {kind} has no chunks to wait for")
    if not 0 < timeout <= MAX_WAIT:
        raise FactoryError("invalid_timeout", f"--timeout must be 1 to {MAX_WAIT} seconds; got {timeout:g}")
    if _final(ctx, kind):
        return {"kind": kind, "done": True, "final": True, "missing": [], "waited": 0}
    return audit_chunks.wait(ctx, kind, lambda: (_chunks(ctx, kind, facts.git_files(ctx.project))[0], _head(ctx.project)),
                             timeout)


def show(ctx: Context, kind: str | None) -> dict:
    kinds = [_kind(kind)] if kind else list(KINDS)
    reports = {}
    for name in kinds:
        path = ctx.state / AUDIT_DIR / f"{name}.json"
        if not path.is_file():
            continue
        try:
            doc = read_json(path)
            changed = facts.changed(ctx.project, doc.get("inputs", []))
            reports[name] = {"saved_at": doc.get("saved_at"), "commit": doc.get("commit"),
                             "findings": len(doc.get("findings", [])), "stale": bool(changed), "changed": changed}
            if isinstance(doc.get("coverage"), dict):
                coverage = doc["coverage"]
                reports[name]["uncovered"] = len(coverage.get("uncovered", []))
                reports[name]["read"] = f"{coverage.get('covered', 0)} of {coverage.get('files', 0)} files read"
                reports[name]["skipped_large"] = len(doc["coverage"].get("skipped_large", []))
            if doc.get("rejected"):
                reports[name]["rejected"] = len(doc["rejected"])
            if doc.get("complete") is False:
                reports[name]["incomplete"] = True
                reports[name]["partial"] = doc.get("partial")
        except (FactoryError, AttributeError, TypeError) as exc:
            reports[name] = {"error": str(exc)}
    return {"reports": reports}


def _save_command(args: argparse.Namespace, ctx: Context) -> dict:
    if args.chunk is not None:
        if args.partial is not None:
            raise FactoryError("invalid_report", "--partial applies to the final save, not to a chunk")
        return save_chunk(ctx, args.kind, args.chunk, None)
    return save(ctx, args.kind, args.draft or args.file, args.partial)


def register(sub: argparse._SubParsersAction) -> None:
    """Add `audit collect`, `save`, `show`, `guide` and `next`."""
    parser = sub.add_parser("audit", help="collect audit facts read-only; save and show judged reports")
    audit_sub = parser.add_subparsers(dest="audit_command", required=True)
    collect_cmd = audit_sub.add_parser("collect", help="print candidates for one kind; creates only the drafts folder")
    collect_cmd.add_argument("kind", metavar="KIND", help="setup, harness, instructions, comments, docs or deadcode")
    collect_cmd.set_defaults(func=lambda args, ctx: collect(ctx, args.kind))
    save_cmd = audit_sub.add_parser("save", help="validate a judged report and store it under .factory/audit/")
    save_cmd.add_argument("kind", metavar="KIND", help="the audit kind the report is for")
    source = save_cmd.add_mutually_exclusive_group()
    source.add_argument("--draft", type=Path, metavar="F", help="the judged draft, .factory/audit/drafts/KIND.json")
    source.add_argument("--file", type=Path, metavar="F", help=argparse.SUPPRESS)  # older name for --draft
    source.add_argument("--chunk", type=int, metavar="N", help="check and store chunk N from drafts/KIND.chunk-N.json")
    save_cmd.add_argument("--partial", metavar="REASON", help="save a hybrid report with in-scope files unread")
    save_cmd.set_defaults(func=_save_command)
    guide_cmd = audit_sub.add_parser("guide", help="print the judging rules for one kind, or apply")
    guide_cmd.add_argument("kind", metavar="KIND", help="an audit kind, or apply")
    guide_cmd.set_defaults(func=lambda args, ctx: audit_guide.guide(ctx, args.kind, KINDS, MODES.get(args.kind)))
    next_cmd = audit_sub.add_parser("next", help="the next scope chunk the draft has not covered")
    next_cmd.add_argument("kind", metavar="KIND", help="instructions, comments or docs")
    next_cmd.add_argument("--draft", type=Path, metavar="F", help="default .factory/audit/drafts/KIND.json")
    next_cmd.add_argument("--chunk", type=int, metavar="N", help="chunk N, whether or not it is covered")
    next_cmd.set_defaults(func=lambda args, ctx: next_chunk(ctx, args.kind, args.draft, args.chunk))
    wait_cmd = audit_sub.add_parser("wait", help="block until every chunk of a kind is stored")
    wait_cmd.add_argument("kind", metavar="KIND", help="instructions, comments or docs")
    wait_cmd.add_argument("--timeout", type=float, default=WAIT_DEFAULT, metavar="S",
                          help=f"seconds to wait, at most {MAX_WAIT} (default {WAIT_DEFAULT})")
    wait_cmd.set_defaults(func=lambda args, ctx: wait(ctx, args.kind, args.timeout))
    show_cmd = audit_sub.add_parser("show", help="saved reports, with stale ones marked")
    show_cmd.add_argument("kind", nargs="?", metavar="KIND", help="one kind; default every kind")
    show_cmd.set_defaults(func=lambda args, ctx: show(ctx, args.kind))
