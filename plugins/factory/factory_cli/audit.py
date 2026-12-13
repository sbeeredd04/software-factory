"""`factory audit`: collect facts for a read-only audit, and save the judged report.

`audit collect KIND` reads the repo and prints findings; it writes nothing and runs no project
command (the setup kind reads the recipe that `factory profile prove` wrote). For the read kinds
(instructions, comments, docs, deadcode) it also prints the `scope`: the files the model reads,
chunked by directory; its findings are hints for that reading. Setup and harness are judged from
the facts. `audit save KIND --file F` refuses a citation that does not hold (audit_cite) and stores the report at
`.factory/audit/<kind>.json` with the commit and the sha256 of every file a finding cites. Saved
reports are not tracked: the folder carries its own `.gitignore`. `audit show` lists saved reports
and marks one stale when a cited file changed. Nothing here changes the project's own files.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
from pathlib import Path

from factory_cli import audit_cite, audit_comments, audit_dead, audit_harness, audit_refs, audit_scope, config, facts, profile
from factory_cli.common import Context, FactoryError, atomic_write, now, read_json, shown, write_json

KINDS = ("setup", "harness", "instructions", "comments", "docs", "deadcode")
READ_KINDS = ("instructions", "comments", "docs", "deadcode")
CONFIDENCE = ("high", "medium", "low", "doubt")
TWO_CITES = ("contradiction", "duplicate_rule")
AUDIT_DIR = "audit"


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
    return {"candidates": cands, "ci_steps": steps, "recipe": recipe, "findings": findings}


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


def collect(ctx: Context, kind: str) -> dict:
    _kind(kind)
    files = facts.git_files(ctx.project)
    if kind == "setup":
        body = _setup(ctx, files)
    elif kind == "harness":
        body = _harness(ctx)
    elif kind in ("instructions", "docs"):
        body = audit_refs.collect(ctx.project, files, instruction=kind == "instructions")
    elif kind == "comments":
        body = {"findings": audit_comments.collect(ctx.project, files)}
    else:
        body = audit_dead.collect(ctx.project, files)
    if kind != "harness":
        audit_cite.attach_quotes(ctx.project, body["findings"])
    if kind in READ_KINDS:
        return {"kind": kind, "commit": _head(ctx.project), "mode": "read", "scope": audit_scope.scope(ctx.project, kind, files),
                **body}
    return {"kind": kind, "commit": _head(ctx.project), "mode": "facts", **body}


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


def _cited(findings: list[dict]) -> list[str]:
    paths = {f["path"] for f in findings if isinstance(f.get("path"), str) and f["path"] != "."}
    paths |= {c["path"] for f in findings for c in f.get("cites", []) if isinstance(c, dict)}
    return sorted(paths)


def save(ctx: Context, kind: str, source: Path) -> dict:
    _kind(kind)
    try:
        doc = json.loads(source.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise FactoryError("invalid_report", f"{source} is not readable JSON: {exc}") from exc
    findings = validate(kind, doc, ctx.project)
    folder = ctx.state / AUDIT_DIR
    if not (folder / ".gitignore").is_file():
        atomic_write(folder / ".gitignore", "*\n")
    report = {"schema": 1, "kind": kind, "commit": _head(ctx.project), "saved_at": now(),
              "findings": findings, "notes": doc.get("notes", ""),
              "inputs": facts.hashes(ctx.project, _cited(findings))}
    path = folder / f"{kind}.json"
    write_json(path, report)
    return {"path": shown(ctx, path), "kind": kind, "findings": len(findings)}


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
        except (FactoryError, AttributeError, TypeError) as exc:
            reports[name] = {"error": str(exc)}
    return {"reports": reports}


def register(sub: argparse._SubParsersAction) -> None:
    """Add `audit collect`, `audit save` and `audit show`."""
    parser = sub.add_parser("audit", help="collect audit facts read-only; save and show judged reports")
    audit_sub = parser.add_subparsers(dest="audit_command", required=True)
    collect_cmd = audit_sub.add_parser("collect", help="print candidate findings for one kind; writes nothing")
    collect_cmd.add_argument("kind", metavar="KIND", help="setup, harness, instructions, comments, docs or deadcode")
    collect_cmd.set_defaults(func=lambda args, ctx: collect(ctx, args.kind))
    save_cmd = audit_sub.add_parser("save", help="validate a judged report and store it under .factory/audit/")
    save_cmd.add_argument("kind", metavar="KIND", help="the audit kind the report is for")
    save_cmd.add_argument("--file", required=True, type=Path, metavar="F", help="the report JSON")
    save_cmd.set_defaults(func=lambda args, ctx: save(ctx, args.kind, args.file))
    show_cmd = audit_sub.add_parser("show", help="saved reports, with stale ones marked")
    show_cmd.add_argument("kind", nargs="?", metavar="KIND", help="one kind; default every kind")
    show_cmd.set_defaults(func=lambda args, ctx: show(ctx, args.kind))
