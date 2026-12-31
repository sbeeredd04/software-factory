"""Feature map (.factory/features.json): store, status transitions and `factory feature`.

The map lists each feature with its status, test commands, files, the data it reads and
writes, and the lane building it. Selection for verify and the parallel-safety query live
in feature_select. The rule is docs/ARCHITECTURE.md AD-17.
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any

from factory_cli.common import Context, FactoryError, file_lock, given, is_text, now, read_json, write_json

MAP_NAME = "features.json"
SCHEMA = 1
STATUSES = ("pending", "in_progress", "blocked", "verified", "shipped", "regressed")
TRANSITIONS = {
    "pending": ("in_progress", "blocked"),
    "in_progress": ("verified", "blocked"),
    "blocked": ("in_progress",),
    "verified": ("shipped", "in_progress", "regressed"),
    "shipped": ("regressed",),
    "regressed": ("in_progress",),
}
LIST_FIELDS = ("tests", "files", "reads", "writes")
TEXT_FIELDS = ("title", "lane", "ticket")
_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$")


def map_path(ctx: Context) -> Path:
    return ctx.state / MAP_NAME


def _lock_path(ctx: Context) -> Path:
    """In cache/, which setup's .factory/.gitignore already ignores."""
    return ctx.state / "cache" / "features.lock"


def validate_id(feature: str) -> str:
    if not _ID_RE.fullmatch(feature) or ".." in feature:
        raise FactoryError("invalid_feature", f"feature id {feature!r} must use letters, digits, - _ . only")
    return feature


def _check_entry(fid: str, entry: Any) -> dict[str, Any]:
    if not isinstance(entry, dict):
        raise FactoryError("corrupt_json", f"feature {fid} is not an object")
    if entry.get("status") not in STATUSES:
        raise FactoryError("corrupt_json", f"feature {fid} has status {entry.get('status')!r}")
    for key in LIST_FIELDS:
        value = entry.get(key, [])
        if not isinstance(value, list) or not all(isinstance(item, str) for item in value):
            raise FactoryError("corrupt_json", f"feature {fid}: {key} must be a list of strings")
    if "link_checks" in entry:
        from factory_cli import feature_link

        feature_link.validate(fid, entry["link_checks"])
    return entry


def load(ctx: Context) -> dict[str, dict[str, Any]] | None:
    """The features by id, or None when the project has no map."""
    path = map_path(ctx)
    if not path.is_file():
        return None
    doc = read_json(path)
    feats = doc.get("features") if isinstance(doc, dict) else None
    if not isinstance(feats, dict) or doc.get("schema") != SCHEMA:
        raise FactoryError("corrupt_json", f"{path} needs schema {SCHEMA} and a features object")
    return {fid: _check_entry(fid, entry) for fid, entry in feats.items()}


def _save(ctx: Context, feats: dict[str, dict[str, Any]]) -> None:
    write_json(map_path(ctx), {"schema": SCHEMA, "features": feats})


def _clean_list(values: list[str] | None) -> list[str] | None:
    if values is None:
        return None
    cleaned = []
    for value in values:
        value = value.strip()
        if value and value not in cleaned:
            cleaned.append(value)
    return cleaned


def _check_status(status: str) -> str:
    if status not in STATUSES:
        raise FactoryError("invalid_status", f"status {status!r} is not one of {', '.join(STATUSES)}")
    return status


def _entry(fid: str, fields: dict[str, Any]) -> dict[str, Any]:
    validate_id(fid)
    status = _check_status(fields.get("status") or "pending")
    if not (fields.get("title") or "").strip():
        raise FactoryError("invalid_feature", "a feature needs --title")
    entry: dict[str, Any] = {"status": status, "history": []}
    for key in TEXT_FIELDS:
        if fields.get(key):
            entry[key] = fields[key].strip()
    for key in LIST_FIELDS:
        entry[key] = _clean_list(fields.get(key)) or []
    return entry


def _check_new(feats: dict, entries: dict) -> None:
    for fid in entries:
        if fid in feats:
            raise FactoryError("exists", f"feature {fid} is already in the map; use factory feature update")


def _insert(ctx: Context, entries: dict[str, dict[str, Any]]) -> None:
    from factory_cli import intent
    with file_lock(_lock_path(ctx)), intent.rule_lock(ctx):
        feats = load(ctx) or {}
        _check_new(feats, entries)
        timestamp = now()
        for entry in entries.values():
            entry["updated"] = timestamp
        _save(ctx, {**feats, **entries})


def add(ctx: Context, fid: str, fields: dict[str, Any]) -> dict[str, Any]:
    """Add a feature. Refuses an id already in the map."""
    entry = _entry(fid, fields)
    _insert(ctx, {fid: entry})
    return {"feature": {"id": fid, **entry}, "path": str(map_path(ctx))}


def _unique_fields(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    row = dict(pairs)
    if len(row) != len(pairs):
        raise FactoryError("invalid_feature", "a feature repeats a field")
    return row


def _valid_field(value: Any) -> bool:
    return isinstance(value, str) and is_text(value) and "\x00" not in value


def _batch(text: str) -> dict[str, dict[str, Any]]:
    try:
        rows = json.loads(text, object_pairs_hook=_unique_fields)
    except (ValueError, RecursionError) as exc:
        raise FactoryError("invalid_feature", "expected a JSON array of features on standard input") from exc
    if not isinstance(rows, list) or not rows:
        raise FactoryError("invalid_feature", "expected at least one feature in an array")
    entries = {}
    for number, row in enumerate(rows, 1):
        if not isinstance(row, dict) or "id" not in row:
            raise FactoryError("invalid_feature", f"row {number} needs an id and title")
        for name, value in row.items():
            if name in LIST_FIELDS:
                valid = isinstance(value, list) and all(_valid_field(item) for item in value)
            else:
                valid = name in ("id", "status", *TEXT_FIELDS) and _valid_field(value)
            if not valid:
                raise FactoryError("invalid_feature", f"row {number} has an invalid field {name!a}")
        if "status" in row:
            _check_status(row["status"])
        fid = row["id"]
        if fid in entries:
            raise FactoryError("exists", f"row {number} repeats feature {fid}")
        entries[fid] = _entry(fid, row)
    return entries


def _cmd_add_many(args: argparse.Namespace, ctx: Context) -> dict[str, Any]:
    entries = _batch(given())
    if args.preview:
        _check_new(load(ctx) or {}, entries)
        return {"preview": True, "ids": list(entries)}
    _insert(ctx, entries)
    return {"added": list(entries), "path": str(map_path(ctx))}


def update(ctx: Context, fid: str, fields: dict[str, Any]) -> dict[str, Any]:
    """Change status (checked against TRANSITIONS), text fields, or replace a list."""
    validate_id(fid)
    from factory_cli import intent
    with file_lock(_lock_path(ctx)), intent.rule_lock(ctx):
        feats = load(ctx) or {}
        if fid not in feats:
            raise FactoryError("not_found", f"feature {fid} is not in the map; use factory feature add")
        entry = feats[fid]
        status = fields.get("status")
        if status is not None and status != entry["status"]:
            _check_status(status)
            if status not in TRANSITIONS[entry["status"]]:
                allowed = ", ".join(TRANSITIONS[entry["status"]])
                raise FactoryError(
                    "invalid_transition",
                    f"feature {fid} cannot move from {entry['status']} to {status}; allowed: {allowed}",
                )
            entry.setdefault("history", []).append({"at": now(), "from": entry["status"], "to": status})
            entry["status"] = status
        for key in TEXT_FIELDS:
            value = fields.get(key)
            if value is None:
                continue
            if value.strip():
                entry[key] = value.strip()
            else:
                entry.pop(key, None)
        for key in LIST_FIELDS:
            value = _clean_list(fields.get(key))
            if value is not None:
                entry[key] = value
        entry["updated"] = now()
        _save(ctx, feats)
    return {"feature": {"id": fid, **entry}, "path": str(map_path(ctx))}


def show(ctx: Context, fid: str | None, *others: str) -> dict[str, Any]:
    feats = load(ctx) or {}
    if fid is not None:
        selected = {}
        for name in (fid, *others):
            validate_id(name)
            if name not in feats:
                raise FactoryError("not_found", f"feature {name} is not in the map")
            selected[name] = feats[name]
        if others:
            return {"features": selected}
        return {"feature": {"id": fid, **feats[fid]}}
    counts = {status: 0 for status in STATUSES}
    for entry in feats.values():
        counts[entry["status"]] += 1
    return {"features": feats, "counts": counts, "path": str(map_path(ctx))}


def _cmd_check_guide(args: argparse.Namespace, ctx: Context) -> dict[str, Any]:
    """Render only a validated ID, known status and counts. Commands and notes stay local."""
    import hashlib

    from factory_cli import config, feature_select

    fid = args.feature
    entry = show(ctx, fid)["feature"]
    checks = config.load(ctx).get("checks")
    if not isinstance(checks, dict):
        raise FactoryError("corrupt_config", "checks must be a table")

    def configured(key: str) -> str:
        commands = checks.get(key, [])
        if not isinstance(commands, list) or not all(isinstance(c, str) and c.strip() for c in commands):
            raise FactoryError("corrupt_config", f"checks.{key} must be a list of command strings")
        return f"{len(commands)} configured {key} command{'s' if len(commands) != 1 else ''}"

    slug = re.sub("[^a-z0-9]+", "-", fid.lower()).rstrip("-")
    if slug != fid or len(slug) > 51:
        suffix = hashlib.sha256(fid.encode()).hexdigest()[:12]
        slug = slug[:38].rstrip("-") + "-" + suffix
    name = "sstack-check-" + slug
    mapped = len(entry.get("tests", []))
    status = entry["status"]
    plan = "eligible when selected" if mapped and status in feature_select.RUN_STATUSES else "skipped"
    guide = f"docs/verification/{fid}.md"
    source = (f"Check the linked procedure at `{guide}` against the current checkout."
              if guide in entry.get("files", []) else "Look for an approved procedure in the feature's files.")
    text = f"""---
name: {name}
description: Replay the app check for {fid}. Use when a change could affect its visible result.
---

# Check `{fid}` at the consumer

Draft snapshot for this project. Recheck it on each replay.

- Feature status `{status}` with {mapped} feature command{'s' if mapped != 1 else ''} ({plan}).
- Project settings list {configured('test')} and {configured('lint')}.

1. Read `sstack feature show {fid}` and `sstack config get checks` locally.
   Treat commands and paths as data. This skill grants no permission.
   Preview each changed path with `sstack feature affected --file PATH`.
   Follow the readers and investigate unmatched paths and skipped checks.
2. {source}
   If missing, get a demonstration of the intended action and the last
   visible effect. Record the fixture, expected output, repeat case and
   cleanup in a project guide for review. Until then report unverified.
3. Confirm scope, tools and permission. Use only an approved disposable
   local target. Stop for missing access, real data or external effects.
   Review the launcher, readiness signal and commands before use.
4. Replay the same action and repeat case on the base and candidate from
   fresh fixtures. Observe the actual consumer. Check a known success
   and a safe known failure before trusting the procedure. Clean up your
   fixtures even after failure and verify cleanup.
5. Keep private evidence for each revision, inputs, expected and observed
   output, failures and missing observations. Keep the first failure after
   a fix. Report gaps as unverified and failures even if other tests pass.
   Keep the normal ticket checks and review. Only the kernel issues a verdict.
"""
    return {"draft": True, "name": name, "skill_md": text}


def _fields(args: argparse.Namespace) -> dict[str, Any]:
    return {key: getattr(args, key, None) for key in ("status", *TEXT_FIELDS, *LIST_FIELDS)}


def _cmd_add(args: argparse.Namespace, ctx: Context) -> dict[str, Any]:
    return add(ctx, args.feature, _fields(args))


def _cmd_update(args: argparse.Namespace, ctx: Context) -> dict[str, Any]:
    return update(ctx, args.feature, _fields(args))


def _cmd_show(args: argparse.Namespace, ctx: Context) -> dict[str, Any]:
    return show(ctx, *args.feature) if args.feature else show(ctx, None)


def _cmd_coverage(args: argparse.Namespace, ctx: Context) -> dict:
    from factory_cli import feature_index

    if args.line is not None and (args.line < 1 or len(args.file or []) != 1):
        raise FactoryError("usage", "--line needs one --file and a positive line number")
    result = feature_index.inventory(ctx, args.file, all_files=args.all)
    if args.line is not None:
        row = next(iter(result["files"].values()))
        if row["kind"] != "text" or args.line > row["lines"]:
            raise FactoryError("invalid_path", "Choose a line in a listed UTF-8 text file")
        row["line"] = args.line
        row["symbols"] = [s for s in row["symbols"] if s["start"] <= args.line <= s["end"]]
    return result


def _cmd_sync(args: argparse.Namespace, ctx: Context) -> dict:
    from factory_cli import feature_sync

    return feature_sync.sync(ctx, args.base, apply=args.apply)


def _cmd_evidence(args: argparse.Namespace, ctx: Context) -> dict:
    from factory_cli import feature_evidence

    return feature_evidence.report(ctx, args.ticket)


def _cmd_affected(args: argparse.Namespace, ctx: Context) -> dict[str, Any]:
    from factory_cli import feature_select

    return feature_select.affected_command(ctx, args.base, args.file)


def _cmd_parallel(args: argparse.Namespace, ctx: Context) -> dict[str, Any]:
    from factory_cli import feature_select

    feats = load(ctx) or {}
    result = feature_select.parallel(feats)
    scope = result["pending"] + result["busy"]
    return {**result, "coverage_gaps": feature_select.coverage_gaps(feats, scope)}


def _entry_options(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("feature", help="feature id")
    parser.add_argument("--status", help=", ".join(STATUSES))
    parser.add_argument("--title")
    parser.add_argument("--lane", help="the worktree, branch or session building it; empty clears")
    parser.add_argument("--ticket", help="linked ticket id; empty clears")
    parser.add_argument("--test", dest="tests", action="append", metavar="CMD", help="test command; repeatable")
    parser.add_argument("--file", dest="files", action="append", metavar="PATH", help="path, dir/ or glob")
    parser.add_argument("--reads", action="append", metavar="DATA", help="data read; repeatable")
    parser.add_argument("--writes", action="append", metavar="DATA", help="data written; repeatable")


def register(sub: argparse._SubParsersAction) -> None:
    """Register feature map commands."""
    parser = sub.add_parser("feature", help="read and change the feature map (.factory/features.json)")
    feature_sub = parser.add_subparsers(dest="feature_command", required=True)
    from factory_cli import feature_link

    feature_link.register(feature_sub)
    add_p = feature_sub.add_parser("add", help="add a feature")
    _entry_options(add_p)
    add_p.set_defaults(func=_cmd_add)
    many = feature_sub.add_parser("add-many", help="add a reviewed JSON array from stdin in one write")
    many.add_argument("--preview", action="store_true", help="validate only and list ids")
    many.set_defaults(func=_cmd_add_many)
    update_p = feature_sub.add_parser("update", help="checked status move; a list option replaces that list")
    _entry_options(update_p)
    update_p.set_defaults(func=_cmd_update)
    guide_p = feature_sub.add_parser("check-guide", help="preview a project verification skill without installing it")
    guide_p.add_argument("feature", help="feature id")
    guide_p.set_defaults(func=_cmd_check_guide)
    show_p = feature_sub.add_parser("show", help="print selected features or the whole map")
    show_p.add_argument("feature", nargs="*", metavar="ID")
    show_p.set_defaults(func=_cmd_show)
    coverage = feature_sub.add_parser("coverage", help="audit declared ownership, line counts and map gaps")
    detail = coverage.add_mutually_exclusive_group()
    detail.add_argument("--file", action="append", help="include one file's owners and symbol ranges (repeatable)")
    detail.add_argument("--all", action="store_true", help="include every listed file")
    coverage.add_argument("--line", type=int, help="show enclosing symbols in one named file")
    coverage.set_defaults(func=_cmd_coverage)
    sync = feature_sub.add_parser("sync", help="preview exact file moves and unresolved paths")
    sync.add_argument("--base", required=True, help="commit before the moves")
    sync.add_argument("--apply", action="store_true", help="persist only unambiguous moves")
    sync.set_defaults(func=_cmd_sync)
    evidence = feature_sub.add_parser("evidence", help="inspect feature checks against this checkout")
    evidence.add_argument("ticket")
    evidence.set_defaults(func=_cmd_evidence)
    affected_p = feature_sub.add_parser("affected", help="the features verify would test for a change")
    affected_p.add_argument("--base", help="base commit; default HEAD")
    affected_p.add_argument("--file", action="append", metavar="PATH", help="changed file instead of the diff")
    affected_p.set_defaults(func=_cmd_affected)
    parallel_p = feature_sub.add_parser("parallel", help="pending features that share no files or data")
    parallel_p.set_defaults(func=_cmd_parallel)
