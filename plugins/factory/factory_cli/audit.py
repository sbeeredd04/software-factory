"""`factory audit`: collect facts for a read-only audit, and save the judged report.

`audit collect KIND` reads the repo and prints candidates; it runs no project command (the setup
kind reads the recipe that `factory profile prove` wrote) and writes only the empty
`.factory/audit/drafts/` folder, where the skill writes its draft with a file tool. The mode says
how the skill judges: `facts` (setup, harness) from the facts; `judge` (deadcode) every candidate
one by one; `hybrid` (instructions, comments, docs) every candidate plus a read of the files in
`scope`, chunked by directory, for the `read_for` classes no rule can find; `audit next KIND`
names the next chunk the draft has not covered. `audit save KIND --draft F` refuses a citation
that does not hold (audit_cite), a report that leaves a candidate unjudged and, unless
`--partial REASON` is given, a hybrid report with in-scope files not covered. It stores the report
at `.factory/audit/<kind>.json` with the commit and the sha256 of every file a finding cites.
Saved reports are not tracked: the folder carries its own `.gitignore`. `audit show` lists saved
reports, marks one stale when a cited file changed and incomplete when it was saved partial.
`audit guide KIND` prints the judging rules (audit_guide). Nothing here changes the project's own
files.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
from pathlib import Path

from factory_cli import (
    audit_cite, audit_comments, audit_dead, audit_guide, audit_harness, audit_refs, audit_scope, audit_verify, config, facts,
    profile,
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
CONFIDENCE = ("high", "medium", "low", "doubt")
TWO_CITES = ("contradiction", "duplicate_rule")
AUDIT_DIR = "audit"
DRAFTS = "drafts"


def _kind(kind: str) -> str:
    if kind not in KINDS:
        raise FactoryError("invalid_kind", f"audit kind must be one of {', '.join(KINDS)}; got {kind!r}")
    return kind


def _head(project: Path) -> str | None:
    out = subprocess.run(["git", "-C", str(project), "rev-parse", "HEAD"], capture_output=True, text=True, check=False)
    return out.stdout.strip() or None if out.returncode == 0 else None


def _finding(path: str, line: int, rule: str, confidence: str, summary: str) -> dict:
    return {"path": path, "line": line, "rule": rule, "confidence": confidence, "summary": summary}


def _symlinks(project: Path) -> list[dict]:
    out = subprocess.run(["git", "-C", str(project), "ls-files", "-s"], capture_output=True, text=True, check=False).stdout
    found = []
    for row in out.splitlines():
        if row.startswith("120000 "):
            rel = row.split("\t", 1)[1]
            target = (project / rel).readlink() if (project / rel).is_symlink() else None
            if target is not None and not target.is_absolute():
                found.append(_finding(rel, 0, "relative_symlink", "low", f"{rel} -> {target} may break in a copy or worktree"))
    return found


def _setup(ctx: Context, files: list[str]) -> dict:
    project = ctx.project
    cands = facts.candidates(project, files)
    steps = facts.ci_steps(project, files)
    recipe = profile.summary(ctx)
    findings = []
    pkg = facts.package_json(project) or {}
    script = (pkg.get("scripts") or {}).get("test") if isinstance(pkg.get("scripts"), dict) else None
    if isinstance(script, str) and facts.NPM_DEFAULT_TEST in script:
        raw = facts.read_text(project / "package.json") or ""
        findings.append(_finding("package.json", facts.line_of(raw, '"test"'), "missing_test_script", "high",
                                 "the test script is the npm placeholder that always fails"))
    if not any(c["kind"] == "test" for c in cands):
        findings.append(_finding(".", 0, "no_test_command", "high", "no test command was found in the repo's files"))
    local = {c["command"] for c in cands if not c["source"].startswith(".github/")}
    for step in steps:
        if facts.recognised(step["command"]) and local and step["command"] not in local and re.search(r"test", step["command"]):
            findings.append(_finding(step["file"], step["line"], "ci_local_mismatch", "medium",
                                     f"CI runs {step['command']!r}; local candidates are {sorted(local)}"))
    if (project / ".gitmodules").is_file():
        findings.append(_finding(".gitmodules", 1, "submodules", "medium", "a fresh worktree needs git submodule update"))
    for rel in files:
        if Path(rel).name in ("Makefile", "tox.ini", "pytest.ini", ".env.example") or rel.startswith(".github/workflows/"):
            for number, line in enumerate((facts.read_text(project / rel) or "").splitlines(), 1):
                if "PYTHONPATH" in line:
                    findings.append(_finding(rel, number, "pythonpath", "medium", "tests depend on a PYTHONPATH set here"))
    findings += _symlinks(project)
    try:
        checks = config.load(ctx).get("checks", {})
    except FactoryError:
        checks = {}
    if cands and not checks.get("test"):
        first = next((c for c in cands if c["kind"] == "test"), cands[0])
        path, _, line = first["source"].rpartition(":")
        findings.append(_finding(path, int(line or 0), "checks_unset", "medium",
                                 f"no test command is recorded; {first['command']!r} is a candidate"))
    for command in recipe.get("commands", []):
        if command.get("status") == "broken":
            findings.append(_finding(profile.RECIPE, 0, "recipe_broken", "high", f"{command['command']}: {command.get('note')}"))
        elif command.get("note") == "base is red":
            findings.append(_finding(profile.RECIPE, 0, "base_red", "high", f"{command['command']} fails on HEAD"))
    return {"commands": cands, "ci_steps": steps, "recipe": recipe, "findings": findings}


def _harness(ctx: Context) -> dict:
    facts_ = audit_harness.collect(ctx)
    findings = []
    settings = audit_harness.SETTINGS
    if facts_["settings"]["problem"]:
        findings.append(_finding(settings, 0, "settings_unreadable", "high", f"settings {facts_['settings']['problem']}"))
    for command in facts_["permissions"]["check_commands_not_allowed"]:
        findings.append(_finding(settings, 0, "check_not_allowed", "high", f"{command!r} will prompt: no allow rule covers it"))
    if facts_["permissions"]["denies_factory"]:
        findings.append(_finding(settings, 0, "denies_factory", "high", "a deny rule names factory"))
    if facts_["local_settings"]["tracked"]:
        findings.append(_finding(audit_harness.LOCAL, 0, "local_settings_tracked", "high", "local settings are committed"))
    for name in facts_["plugin_name_collisions"]:
        findings.append(_finding(settings, 0, "plugin_collision", "medium", f"two enabled plugins are named {name}"))
    return {"harness": facts_, "findings": findings}


def code_is_reason(ctx: Context) -> bool:
    try:
        return config.lookup(config.load(ctx), "audit.code_is_reason") is True
    except FactoryError:
        return False


def candidate_id(item: dict) -> str:
    return f"{item.get('rule')}:{item.get('path')}:{item.get('line')}"


def _body(ctx: Context, kind: str, files: list[str]) -> dict:
    if kind == "setup":
        return _setup(ctx, files)
    if kind == "harness":
        return _harness(ctx)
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


def _check_cite(cite: object, where: str) -> dict:
    if not isinstance(cite, dict) or not isinstance(cite.get("path"), str) or not cite["path"].strip():
        raise FactoryError("invalid_report", f"{where} needs a path")
    if Path(cite["path"]).is_absolute() or ".." in Path(cite["path"]).parts:
        raise FactoryError("invalid_report", f"{where} path must be relative to the project")
    if not isinstance(cite.get("line"), int) or isinstance(cite.get("line"), bool) or cite["line"] < 0:
        raise FactoryError("invalid_report", f"{where} needs an integer line (0 for the whole file)")
    return cite


def validate(kind: str, doc: object, project: Path | None = None) -> list[dict]:
    if not isinstance(doc, dict) or not isinstance(doc.get("findings"), list):
        raise FactoryError("invalid_report", "the report must be a JSON object with a findings list")
    if doc.get("kind", kind) != kind:
        raise FactoryError("invalid_report", f"the report is for {doc.get('kind')!r}, not {kind!r}")
    findings = []
    for index, item in enumerate(doc["findings"], 1):
        where = f"finding {index}"
        if not isinstance(item, dict) or not isinstance(item.get("rule"), str) or not isinstance(item.get("summary"), str):
            raise FactoryError("invalid_report", f"{where} needs rule and summary")
        if item.get("confidence") not in CONFIDENCE:
            raise FactoryError("invalid_report", f"{where} confidence must be one of {', '.join(CONFIDENCE)}")
        _check_cite(item, where)
        cites = item.get("cites", [])
        if not isinstance(cites, list):
            raise FactoryError("invalid_report", f"{where} cites must be a list")
        if item["rule"] in TWO_CITES and len(cites) < 2:
            raise FactoryError("invalid_report", f"{where} ({item['rule']}) needs two citations in cites")
        for cite in cites:
            _check_cite(cite, where)
        findings.append({**item, "id": str(item.get("id") or f"{kind}-{index}")})
    problems = audit_cite.check(project, kind, findings) if project is not None else []
    if problems:
        raise FactoryError("invalid_report", "citations that do not hold: " + "; ".join(problems))
    return findings


def _covered(doc: dict) -> list[str]:
    """The paths of the draft's covered entries, for `audit next`."""
    covered = doc.get("covered", [])
    return audit_verify.covered_paths(covered) if isinstance(covered, list) else []


def _chunks(ctx: Context, kind: str, files: list[str]) -> tuple[list[list[str]], list[str]]:
    """The scope's chunk file lists, and the in-scope files over the size limit that no chunk holds."""
    scope = audit_scope.scope(ctx.project, kind, files) or {"chunks": []}
    return [chunk["files"] for chunk in scope["chunks"]], scope.get("skipped_large", [])


def _judged(ctx: Context, kind: str, doc: dict, findings: list[dict], partial: str | None) -> tuple[dict, list[dict]]:
    """Refuse a report that leaves a kernel candidate unjudged or, unless partial, an in-scope file unread.

    Also returns the candidates whose drop did not hold, which stay findings."""
    files = facts.git_files(ctx.project)
    body = _body(ctx, kind, files)
    ids = [candidate_id(item) for item in body["findings"]]
    kept = {item.get("candidate") or candidate_id(item) for item in findings}
    dropped = audit_verify.dropped(doc)
    missing = [i for i in dict.fromkeys(ids) if i not in kept and i not in dropped]
    if missing:
        more = f" and {len(missing) - SHOWN} more" if len(missing) > SHOWN else ""
        raise FactoryError("invalid_report", f"{len(missing)} candidates are not judged (keep each as a finding or "
                                             f"list it in dropped with a reason): {', '.join(missing[:SHOWN])}{more}")
    audit_cite.attach_quotes(ctx.project, body["findings"])
    refused = audit_verify.refused_drops(ctx.project, body["findings"], ids, kept, dropped)
    judged = {"candidates": len(set(ids)), "kept": len(set(ids) & kept) + len(refused),
              "dropped": len(set(ids) & set(dropped)) - len(refused), "drops_refused": len(refused)}
    if MODES[kind] == "hybrid":
        problems = audit_verify.covered_problems(ctx.project, doc.get("covered", []))
        if problems:
            more = f" and {len(problems) - SHOWN} more" if len(problems) > SHOWN else ""
            raise FactoryError("invalid_report", f"covered entries that do not match their files: "
                                                 f"{'; '.join(problems[:SHOWN])}{more}")
        covered = set(_covered(doc))
        chunks, too_large = _chunks(ctx, kind, files)
        in_scope = [rel for chunk in chunks for rel in chunk]
        uncovered = [rel for rel in in_scope if rel not in covered]
        if uncovered and not partial:
            more = f" and {len(uncovered) - SHOWN} more" if len(uncovered) > SHOWN else ""
            raise FactoryError("invalid_report", f"{len(uncovered)} of {len(in_scope)} in-scope files are not in covered: "
                                                 f"{', '.join(uncovered[:SHOWN])}{more}. Read them (factory audit next "
                                                 f"{kind} gives the next chunk) or save with --partial \"<reason>\"")
        if uncovered and len(uncovered) == len(in_scope):
            raise FactoryError("invalid_report", f"--partial needs files read first: covered has none of the {len(in_scope)} "
                                                 f"in-scope files. Run factory audit next {kind} and read its files; --partial "
                                                 f"is for stopping part way, never instead of reading")
        judged["coverage"] = {"files": len(in_scope), "covered": len(in_scope) - len(uncovered), "uncovered": uncovered,
                              "skipped_large": too_large}
        judged["complete"] = not uncovered
        if uncovered:
            judged["partial"] = partial
    return judged, refused


def _cited(findings: list[dict]) -> list[str]:
    paths = {f["path"] for f in findings if isinstance(f.get("path"), str) and f["path"] != "."}
    paths |= {c["path"] for f in findings for c in f.get("cites", []) if isinstance(c, dict)}
    return sorted(paths)


def save(ctx: Context, kind: str, source: Path, partial: str | None = None) -> dict:
    _kind(kind)
    source = source if source.is_absolute() else ctx.project / source
    if partial is not None and not partial.strip():
        raise FactoryError("invalid_report", "--partial needs a reason")
    try:
        doc = json.loads(source.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise FactoryError("invalid_report", f"{source} is not readable JSON: {exc}") from exc
    findings = validate(kind, doc, ctx.project)
    judged, refused = _judged(ctx, kind, doc, findings, partial) if MODES[kind] != "facts" else ({}, [])
    findings = findings + refused
    folder = _folder(ctx)
    report = {"schema": 1, "kind": kind, "commit": _head(ctx.project), "saved_at": now(),
              "findings": findings, "notes": doc.get("notes", ""), **judged,
              "inputs": facts.hashes(ctx.project, _cited(findings))}
    path = folder / f"{kind}.json"
    write_json(path, report)
    draft_path(ctx, kind).unlink(missing_ok=True)  # the next audit of this kind starts from chunk 1
    out = {"path": shown(ctx, path), "kind": kind, "findings": len(findings)}
    if judged:
        out["candidates"] = {k: judged[k] for k in ("candidates", "kept", "dropped", "drops_refused")}
        if refused:
            out["drops_refused"] = [{"id": f["id"], "why": f["drop_refused"]} for f in refused[:SHOWN]]
    if "coverage" in judged:
        uncovered = judged["coverage"]["uncovered"]
        out["uncovered"] = {"count": len(uncovered), "files": uncovered[:SHOWN]}
        out["complete"] = judged["complete"]
        out["skipped_large"] = judged["coverage"]["skipped_large"]
    return out


def next_chunk(ctx: Context, kind: str, draft: Path | None) -> dict:
    """The first scope chunk with files the draft's covered list lacks; done when there is none."""
    _kind(kind)
    if MODES[kind] != "hybrid":
        raise FactoryError("no_scope", f"audit kind {kind} has no files to read; judge its candidates")
    source = draft_path(ctx, kind) if draft is None else draft if draft.is_absolute() else ctx.project / draft
    covered: set[str] = set()
    if source.is_file():
        try:
            doc = json.loads(source.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise FactoryError("invalid_report", f"{source} is not readable JSON: {exc}") from exc
        covered = set(_covered(doc if isinstance(doc, dict) else {}))
    chunks, too_large = _chunks(ctx, kind, facts.git_files(ctx.project))
    left = [(n, [rel for rel in chunk if rel not in covered]) for n, chunk in enumerate(chunks, 1)]
    left = [(n, files) for n, files in left if files]
    out = {"kind": kind, "draft": shown(ctx, source), "chunks": len(chunks), "chunks_left": len(left),
           "uncovered": sum(len(files) for _, files in left), "done": not left, "skipped_large": too_large}
    if left:
        out["chunk"], out["files"] = left[0]
    return out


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
            if doc.get("complete") is False:
                reports[name]["incomplete"] = True
                reports[name]["partial"] = doc.get("partial")
        except (FactoryError, AttributeError, TypeError) as exc:
            reports[name] = {"error": str(exc)}
    return {"reports": reports}


def register(sub: argparse._SubParsersAction) -> None:
    """Add `audit collect`, `save`, `show`, `guide` and `next`."""
    parser = sub.add_parser("audit", help="collect audit facts read-only; save and show judged reports")
    audit_sub = parser.add_subparsers(dest="audit_command", required=True)
    collect_cmd = audit_sub.add_parser("collect", help="print candidates for one kind; creates only the drafts folder")
    collect_cmd.add_argument("kind", metavar="KIND", help="setup, harness, instructions, comments, docs or deadcode")
    collect_cmd.set_defaults(func=lambda args, ctx: collect(ctx, args.kind))
    save_cmd = audit_sub.add_parser("save", help="validate a judged report and store it under .factory/audit/")
    save_cmd.add_argument("kind", metavar="KIND", help="the audit kind the report is for")
    source = save_cmd.add_mutually_exclusive_group(required=True)
    source.add_argument("--draft", type=Path, metavar="F", help="the judged draft, .factory/audit/drafts/KIND.json")
    source.add_argument("--file", type=Path, metavar="F", help=argparse.SUPPRESS)  # older name for --draft
    save_cmd.add_argument("--partial", metavar="REASON", help="save a hybrid report with in-scope files unread")
    save_cmd.set_defaults(func=lambda args, ctx: save(ctx, args.kind, args.draft or args.file, args.partial))
    guide_cmd = audit_sub.add_parser("guide", help="print the judging rules for one kind, or apply")
    guide_cmd.add_argument("kind", metavar="KIND", help="an audit kind, or apply")
    guide_cmd.set_defaults(func=lambda args, ctx: audit_guide.guide(ctx, args.kind, KINDS, MODES.get(args.kind)))
    next_cmd = audit_sub.add_parser("next", help="the next scope chunk the draft has not covered")
    next_cmd.add_argument("kind", metavar="KIND", help="instructions, comments or docs")
    next_cmd.add_argument("--draft", type=Path, metavar="F", help="default .factory/audit/drafts/KIND.json")
    next_cmd.set_defaults(func=lambda args, ctx: next_chunk(ctx, args.kind, args.draft))
    show_cmd = audit_sub.add_parser("show", help="saved reports, with stale ones marked")
    show_cmd.add_argument("kind", nargs="?", metavar="KIND", help="one kind; default every kind")
    show_cmd.set_defaults(func=lambda args, ctx: show(ctx, args.kind))
