"""Feature map (.factory/features.json): store, status transitions and `factory feature`.

The map lists each feature with its status, test commands, files, the data it reads and
writes, and the lane building it. Selection for verify and the parallel-safety query live
in feature_select. The rule is docs/ARCHITECTURE.md AD-17.
"""

from __future__ import annotations

import argparse
import re
from pathlib import Path
from typing import Any

from factory_cli.common import Context, FactoryError, file_lock, now, read_json, write_json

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


def add(ctx: Context, fid: str, fields: dict[str, Any]) -> dict[str, Any]:
    """Add a feature. Refuses an id already in the map."""
    validate_id(fid)
    status = _check_status(fields.get("status") or "pending")
    if not (fields.get("title") or "").strip():
        raise FactoryError("invalid_feature", "a feature needs --title")
    from factory_cli import intent
    with file_lock(_lock_path(ctx)), intent.rule_lock(ctx):
        feats = load(ctx) or {}
        if fid in feats:
            raise FactoryError("exists", f"feature {fid} is already in the map; use factory feature update")
        entry: dict[str, Any] = {"status": status, "updated": now(), "history": []}
        for key in TEXT_FIELDS:
            if fields.get(key):
                entry[key] = fields[key].strip()
        for key in LIST_FIELDS:
            entry[key] = _clean_list(fields.get(key)) or []
        feats[fid] = entry
        _save(ctx, feats)
    return {"feature": {"id": fid, **entry}, "path": str(map_path(ctx))}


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


def show(ctx: Context, fid: str | None) -> dict[str, Any]:
    feats = load(ctx) or {}
    if fid is not None:
        validate_id(fid)
        if fid not in feats:
            raise FactoryError("not_found", f"feature {fid} is not in the map")
        return {"feature": {"id": fid, **feats[fid]}}
    counts = {status: 0 for status in STATUSES}
    for entry in feats.values():
        counts[entry["status"]] += 1
    return {"features": feats, "counts": counts, "path": str(map_path(ctx))}


def _fields(args: argparse.Namespace) -> dict[str, Any]:
    return {key: getattr(args, key, None) for key in ("status", *TEXT_FIELDS, *LIST_FIELDS)}


def _cmd_add(args: argparse.Namespace, ctx: Context) -> dict[str, Any]:
    return add(ctx, args.feature, _fields(args))


def _cmd_update(args: argparse.Namespace, ctx: Context) -> dict[str, Any]:
    return update(ctx, args.feature, _fields(args))


def _cmd_show(args: argparse.Namespace, ctx: Context) -> dict[str, Any]:
    return show(ctx, args.feature)


def _cmd_affected(args: argparse.Namespace, ctx: Context) -> dict[str, Any]:
    from factory_cli import feature_select

    return feature_select.affected_command(ctx, args.base, args.file)


def _cmd_parallel(args: argparse.Namespace, ctx: Context) -> dict[str, Any]:
    from factory_cli import feature_select

    return feature_select.parallel(load(ctx) or {})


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
    """Add `feature add|update|show|affected|parallel`."""
    parser = sub.add_parser("feature", help="read and change the feature map (.factory/features.json)")
    feature_sub = parser.add_subparsers(dest="feature_command", required=True)
    add_p = feature_sub.add_parser("add", help="add a feature")
    _entry_options(add_p)
    add_p.set_defaults(func=_cmd_add)
    update_p = feature_sub.add_parser("update", help="checked status move; a list option replaces that list")
    _entry_options(update_p)
    update_p.set_defaults(func=_cmd_update)
    show_p = feature_sub.add_parser("show", help="print one feature or the whole map")
    show_p.add_argument("feature", nargs="?")
    show_p.set_defaults(func=_cmd_show)
    affected_p = feature_sub.add_parser("affected", help="the features verify would test for a change")
    affected_p.add_argument("--base", help="base commit; default HEAD")
    affected_p.add_argument("--file", action="append", metavar="PATH", help="changed file instead of the diff")
    affected_p.set_defaults(func=_cmd_affected)
    parallel_p = feature_sub.add_parser("parallel", help="pending features that share no files or data")
    parallel_p.set_defaults(func=_cmd_parallel)
