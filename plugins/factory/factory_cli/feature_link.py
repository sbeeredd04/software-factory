"""Assign existing reader checks to declared data links. No command execution."""
from __future__ import annotations

import argparse
import json
from contextlib import ExitStack

from factory_cli import features
from factory_cli.common import Context, FactoryError, file_lock, given, now, write_json


def validate(reader: str, checks: list) -> None:
    """Reject malformed references. Changing a read, write or test can leave a well-formed stale one."""
    error = FactoryError("corrupt_json", f"feature {reader}: expected one link check per writer and data name")
    if not isinstance(checks, list):
        raise error
    seen = set()
    for item in checks:
        if not (isinstance(item, dict) and set(item) == {"writer", "data", "command"}
                and all(features._valid_field(v) and v.strip() for v in item.values())):
            raise error
        try:
            features.validate_id(item["writer"])
        except FactoryError as exc:
            raise error from exc
        key = item["writer"], item["data"]
        if key in seen:
            raise error
        seen.add(key)


def _valid(feats: dict, reader: str, writer: str, data: str, command: str) -> bool:
    from factory_cli import feature_select

    return (data in feats.get(writer, {}).get("writes", ())
            and command in feats[reader].get("tests", ())
            and any(feature_select.overlaps(data, name) for name in feats[reader].get("reads", ())))


def declarations(feats: dict) -> list[dict]:
    rows = []
    for reader, entry in feats.items():
        for check in entry.get("link_checks", ()):
            rows.append({**check, "reader": reader, "valid": _valid(feats, reader, **check)})
    return sorted(rows, key=lambda r: (r["writer"], r["reader"], r["data"]))


def _apply(feats: dict, rows: list[dict], *, remove: bool, replace: bool) -> int:
    """Validate against the same map, then update only the readers with a changed assignment."""
    indexed, changed = {}, set()
    count = 0
    for number, row in enumerate(rows, 1):
        writer, reader, data = row["writer"], row["reader"], row["data"]
        features.validate_id(writer)
        features.validate_id(reader)
        if reader not in feats or (not remove and writer not in feats):
            raise FactoryError("not_found", f"Row {number} needs feature IDs in the map")
        if reader not in indexed:
            indexed[reader] = {(c["writer"], c["data"]): c for c in feats[reader].get("link_checks", ())}
        checks = indexed[reader]
        key = writer, data
        if remove:
            if checks.pop(key, None) is None:
                continue
        else:
            check = {"writer": writer, "data": data, "command": row["command"]}
            if not data.strip() or not row["command"].strip() or not _valid(feats, reader, **check):
                raise FactoryError("invalid_feature", f"Row {number} needs a declared data link and an exact reader test")
            if checks.get(key) == check:
                continue
            if key in checks and not replace:
                raise FactoryError("exists", f"Row {number} would replace an assignment. Use feature link to change it")
            checks[key] = check
        changed.add(reader)
        count += 1
    timestamp = now()
    for reader in changed:
        entry = feats[reader]
        checks = indexed[reader]
        if checks:
            entry["link_checks"] = [checks[key] for key in sorted(checks)]
        else:
            entry.pop("link_checks")
        entry["updated"] = timestamp
    return count


def _edit(ctx: Context, rows: list[dict], *, preview: bool = False, remove: bool = False, replace: bool = False) -> int:
    from factory_cli import intent

    path, lock = features.map_path(ctx), features._lock_path(ctx)
    if ctx.lane or any(p.is_symlink() for p in (ctx.state, path, lock.parent, lock, lock.parent / "principles.lock")):
        raise FactoryError("invalid_feature", "Edit links in the checkout owning the map without symlinks")
    if not path.is_file():
        raise FactoryError("not_found", "No feature map. Add a feature first")
    with ExitStack() as stack:
        if not preview:
            stack.enter_context(file_lock(lock))
            stack.enter_context(intent.rule_lock(ctx))
        original = path.read_bytes()
        try:
            doc = json.loads(original, object_pairs_hook=features._unique_fields)
        except (ValueError, RecursionError) as exc:
            raise FactoryError("corrupt_json", "Invalid feature map") from exc
        feats = features.load(ctx)
        if not isinstance(doc, dict) or doc.get("features") != feats or doc.get("schema") != features.SCHEMA:
            raise FactoryError("invalid_feature", "Feature map changed. Retry with the latest map")
        count = _apply(doc["features"], rows, remove=remove, replace=replace)
        if count and not preview:
            if path.read_bytes() != original:
                raise FactoryError("invalid_feature", "Feature map changed. Retry with the latest map")
            write_json(path, doc)
        return count


def _command(args: argparse.Namespace, ctx: Context) -> dict:
    if len(args.data) != 1 or (args.test and len(args.test) != 1):
        raise FactoryError("usage", "Choose one data name and one reader test or --remove")
    link = {"writer": args.writer, "reader": args.reader, "data": args.data[0]}
    row = link if args.remove else {**link, "command": args.test[0]}
    changed = bool(_edit(ctx, [row], remove=args.remove, replace=True))
    return {**link, "changed": changed, "removed": changed and args.remove}


def _many(args: argparse.Namespace, ctx: Context) -> dict:
    try:
        rows = json.loads(given(), object_pairs_hook=features._unique_fields)
    except (ValueError, RecursionError) as exc:
        raise FactoryError("invalid_feature", "Expected a JSON array of link assignments on standard input") from exc
    if not isinstance(rows, list) or not rows:
        raise FactoryError("invalid_feature", "Expected at least one link assignment in an array")
    seen = set()
    for number, row in enumerate(rows, 1):
        if not (isinstance(row, dict) and set(row) == {"writer", "reader", "data", "command"}
                and all(features._valid_field(v) and v.strip() for v in row.values())):
            raise FactoryError("invalid_feature", f"Row {number} needs exactly writer, reader, data and command strings")
        key = row["writer"], row["reader"], row["data"]
        if key in seen:
            raise FactoryError("invalid_feature", f"Row {number} repeats a link assignment")
        seen.add(key)
    added = _edit(ctx, rows, preview=args.preview)
    return {"preview": args.preview, "total": len(rows), "added": added, "unchanged": len(rows) - added}


def register(feature_sub: argparse._SubParsersAction) -> None:
    parser = feature_sub.add_parser("link", help="name one existing reader check for a declared data link")
    parser.add_argument("writer")
    parser.add_argument("reader")
    parser.add_argument("--data", action="append", required=True, metavar="NAME")
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--test", action="append", metavar="COMMAND", help="exact command already on the reader")
    action.add_argument("--remove", action="store_true", help="forget this link's check, retaining the test")
    parser.set_defaults(func=_command)
    many = feature_sub.add_parser("link-many", help="assign a JSON array of existing reader checks from stdin")
    many.add_argument("--preview", action="store_true", help="validate and count assignments without writing")
    many.set_defaults(func=_many)
