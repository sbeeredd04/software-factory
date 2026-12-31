"""Name an existing reader check for one declared data link. No command execution."""
from __future__ import annotations

import argparse
import json

from factory_cli import features
from factory_cli.common import Context, FactoryError, file_lock, now, write_json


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


def _command(args: argparse.Namespace, ctx: Context) -> dict:
    from factory_cli import intent

    if len(args.data) != 1 or (args.test and len(args.test) != 1):
        raise FactoryError("usage", "Choose one data name and one reader test or --remove")
    writer, reader, data = args.writer, args.reader, args.data[0]
    features.validate_id(writer)
    features.validate_id(reader)
    path, lock = features.map_path(ctx), features._lock_path(ctx)
    if ctx.lane or any(p.is_symlink() for p in (ctx.state, path, lock.parent, lock, lock.parent / "principles.lock")):
        raise FactoryError("invalid_feature", "Edit links in the checkout owning the map without symlinks")
    if not path.is_file():
        raise FactoryError("not_found", "No feature map. Add a feature first")
    with file_lock(lock), intent.rule_lock(ctx):
        original = path.read_bytes()
        try:
            doc = json.loads(original, object_pairs_hook=features._unique_fields)
        except ValueError as exc:
            raise FactoryError("corrupt_json", "Invalid feature map") from exc
        feats = features.load(ctx)
        if not feats or reader not in feats or (not args.remove and writer not in feats):
            raise FactoryError("not_found", "Choose feature IDs in the map")
        if not isinstance(doc, dict) or doc.get("features") != feats or doc.get("schema") != features.SCHEMA:
            raise FactoryError("invalid_feature", "Feature map changed. Retry with the latest map")
        entry = doc["features"][reader]
        checks = entry.get("link_checks", [])
        kept = [c for c in checks if (c["writer"], c["data"]) != (writer, data)]
        changed = len(kept) != len(checks)
        if not args.remove:
            check = {"writer": writer, "data": data, "command": args.test[0]}
            if not data.strip() or not args.test[0].strip() or not _valid(feats, reader, **check):
                raise FactoryError("invalid_feature", "Use a declared data link and an exact existing reader test")
            changed = check not in checks
            kept.append(check)
        if changed:
            if kept:
                entry["link_checks"] = sorted(kept, key=lambda c: (c["writer"], c["data"]))
            else:
                entry.pop("link_checks")
            entry["updated"] = now()
            if path.read_bytes() != original:
                raise FactoryError("invalid_feature", "Feature map changed. Retry with the latest map")
            write_json(path, doc)
        return {"writer": writer, "reader": reader, "data": data, "changed": changed, "removed": changed and args.remove}


def register(feature_sub: argparse._SubParsersAction) -> None:
    parser = feature_sub.add_parser("link", help="name one existing reader check for a declared data link")
    parser.add_argument("writer")
    parser.add_argument("reader")
    parser.add_argument("--data", action="append", required=True, metavar="NAME")
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--test", action="append", metavar="COMMAND", help="exact command already on the reader")
    action.add_argument("--remove", action="store_true", help="forget this link's check, retaining the test")
    parser.set_defaults(func=_command)
