"""Project exact, unique file moves onto existing declarations. Never infer behavior."""
from __future__ import annotations

import hashlib
import json
import os
import stat
from collections import Counter, defaultdict
from contextlib import ExitStack
from pathlib import Path

from factory_cli import fair_base, feature_select, features
from factory_cli.common import Context, FactoryError, file_lock, now, run_git, worktrees, write_json


def _literal(name: str) -> bool:
    return (name.isprintable() and name == name.strip() and not any(c in name for c in "*?[\\")
            and not any(part.lower() in ("", ".", "..", ".git", ".factory") for part in name.split("/")))


def _inspect(root: Path, name: str) -> str:
    if not _literal(name):
        return "unsafe_or_pattern"
    path = root
    try:
        for part in name.split("/"):
            path /= part
            mode = path.lstat().st_mode
            if stat.S_ISLNK(mode):
                return "symlink"
        return "changed" if stat.S_ISREG(mode) else "not_regular"
    except FileNotFoundError:
        return "missing"
    except OSError:
        return "unreadable"


def _blob(root: Path, name: str, length: int) -> tuple[str, str]:
    """Git's object ID for the actual bytes. Never run a checkout's Git filters."""
    with ExitStack() as stack:
        parent = None
        for part in (str(root), *name.split("/")[:-1]):
            parent = os.open(part, os.O_RDONLY | os.O_NOFOLLOW | os.O_DIRECTORY, dir_fd=parent)
            stack.callback(os.close, parent)
        fd = os.open(Path(name).name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=parent)
        stream = stack.enter_context(os.fdopen(fd, "rb"))
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode):
            raise OSError("File changed during sync")
        digest = hashlib.new("sha256" if length == 64 else "sha1", usedforsecurity=False)
        digest.update(f"blob {info.st_size}\0".encode())
        for chunk in iter(lambda: stream.read(131072), b""):
            digest.update(chunk)
        if info.st_mtime_ns != os.fstat(fd).st_mtime_ns:
            raise OSError("File changed during sync")
        return digest.hexdigest(), "100755" if info.st_mode & stat.S_IXUSR else "100644"


def _conflict(feats: dict, old: str, new: str) -> bool:
    for entry in feats.values():
        for pattern in entry.get("files", ()):
            key = feature_select._file_key(pattern)
            if key != old and (feature_select.overlaps(old, key) or feature_select.overlaps(new, key)):
                return True
        for pattern in entry.get("reads", []) + entry.get("writes", []):
            key = feature_select._file_key(pattern)
            if feature_select.overlaps(old, key) or feature_select.overlaps(new, key):
                return True
        if any(old in command for command in entry.get("tests", ())):
            return True
    return False


def _tree(root: Path, ref: str) -> dict:
    tree = {}
    for row in fair_base._git(root, "ls-tree", "-rlz", "--end-of-options", ref).split("\0"):
        if row:
            meta, path = row.split("\t", 1)
            mode, _, oid, size = meta.split()
            tree[path] = (oid, mode, size)
    return tree


def _moves(root: Path, base: str, feats: dict, review: dict, audit: bool, head: dict | None = None) -> list[dict]:
    owners = defaultdict(set)
    deleted = {name for name, reason in review.items() if reason == "missing"}
    for fid, entry in feats.items():
        for pattern in entry.get("files", ()):
            name = feature_select._file_key(pattern)
            if audit and name not in review and _literal(name) and _inspect(root, name) == "missing":
                review[name] = "missing"
            if name in deleted:
                owners[name].add(fid)
    if not owners or {"unreadable", "unsafe_or_pattern"}.intersection(review.values()):
        if audit and "changed" in review.values():
            names = set(fair_base._git(root, "ls-tree", "-rz", "--name-only", "--end-of-options", base).split("\0"))
            for name, reason in review.items():
                if reason == "changed" and name not in names:
                    review[name] = "added"
        return []

    # Git's default rename pairing is not evidence of uniqueness. Count unchanged copies too.
    tree = _tree(root, base)
    counts = Counter(oid for oid, _, _ in tree.values())
    candidates = {name: tree[name] for name in owners if name in tree}
    sizes = {int(size) for _, mode, size in candidates.values() if mode in ("100644", "100755") and size != "0"}
    copies = defaultdict(list)
    length = len(next(iter(counts), ""))
    for name, reason in review.items():
        if reason != "changed":
            continue
        if name not in tree:
            review[name] = "added"
        try:
            if (root / name).lstat().st_size in sizes:
                oid, mode = _blob(root, name, length)
                copies[oid].append((name, mode))
        except OSError:
            review[name] = "unreadable"
            return []

    moves = []
    for old, (oid, mode, _) in sorted(candidates.items()):
        if counts[oid] != 1 or len(copies[oid]) != 1:
            review[old] = "ambiguous" if counts[oid] > 1 or copies[oid] else "missing_or_edited"
            continue
        new, new_mode = copies[oid][0]
        if new in tree or mode != new_mode or _conflict(feats, old, new):
            review[old] = "conflict"
            continue
        if head is not None and (old in head or head.get(new) != tree[old]):
            raise FactoryError("uncommitted", "The exact move is not in HEAD")
        moves.append({"from": old, "to": new, "features": sorted(owners[old])})
        del review[old], review[new]
    return moves


def _report(ctx: Context, base: str, feats: dict, paths: list[str], *, audit: bool, head: dict | None = None) -> dict:
    review = {name: _inspect(ctx.project, name) for name in sorted(set(paths))}
    moves = _moves(ctx.project, base, feats, review, audit, head) if audit or "missing" in review.values() else []
    return {"base": base, "moves": moves, "changed": False, "applied": False,
            "review": [{"path": name, "reason": review[name]} for name in sorted(review)]}


def projected(ctx: Context, base: str, feats: dict, paths: list[str]) -> tuple[dict, dict]:
    """Retain original matches for the base side of verification. No canonical writes."""
    report = _report(ctx, base, feats, paths, audit=False)
    result = feats.copy()
    for move in report["moves"]:
        for fid in move["features"]:
            result[fid] = {**result[fid], "files": [*result[fid]["files"], move["to"]]}
    return result, report


def fingerprint(feats: dict) -> str:
    """Bind an automatic write to the declarations seen before the checks ran."""
    return hashlib.sha256(json.dumps(feats, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def _opted_in(ctx: Context) -> bool:
    from factory_cli import config

    settings = config.load(ctx).get("features")
    return isinstance(settings, dict) and settings.get("sync_moves") is True


def after_pass(ctx: Context, base: str, selected: dict, *, enabled: bool = False) -> dict | None:
    """Optional maintenance after a successful verdict. A pending move cannot change that verdict."""
    count = len(selected.get("moves", []))
    if not count:
        return None
    pending = {"applied": 0, "pending": count}
    try:
        if ctx.lane:
            return {**pending, "why": "lane"}
        if enabled is not True or not _opted_in(ctx):
            return {**pending, "why": "disabled"}
        result = _sync(ctx, base, True, selected)
        if result["changed"]:
            return {"applied": count, "pending": 0}
        return {**pending, "why": result.get("reason", "moves_changed")}
    except FactoryError as exc:
        return {**pending, "why": exc.code}
    except Exception:
        return {**pending, "why": "sync_error"}


def sync(ctx: Context, base: str, *, apply: bool = False) -> dict:
    return _sync(ctx, base, apply, None)


def _sync(ctx: Context, base: str, apply: bool, selected: dict | None) -> dict:
    """Recompute from current declarations under the same locks as feature update."""
    path = features.map_path(ctx)
    lock = features._lock_path(ctx)
    if any(p.is_symlink() for p in (ctx.state, path, lock.parent, lock, lock.parent / "principles.lock")):
        raise FactoryError("invalid_feature", "Cannot sync a feature map through symlinks")
    if not path.exists():
        return {"base": base, "moves": [], "review": [], "changed": False, "applied": apply, "reason": "no_map"}
    sha = run_git(ctx.project, "rev-parse", "--verify", "--end-of-options", f"{base}^{{commit}}").strip()
    if not apply:
        return _report(ctx, sha, features.load(ctx) or {}, feature_select.changed_files(ctx.project, sha), audit=True)
    if ctx.lane:
        raise FactoryError("invalid_feature", "Apply file moves in the checkout owning the map")
    from factory_cli import intent

    with file_lock(lock), intent.rule_lock(ctx):
        feats = features.load(ctx)
        if feats is None:
            raise FactoryError("not_found", "No feature map. Add a feature first")
        if selected is not None and selected.get("_sync_map") != fingerprint(feats):
            raise FactoryError("map_changed", "Feature declarations changed during verification")
        original = path.read_bytes()
        paths = feature_select.changed_files(ctx.project, sha)
        report = _report(ctx, sha, feats, paths, audit=True)
        if selected is not None and selected["moves"] != report["moves"]:
            raise FactoryError("moves_changed", "File moves changed during verification")
        report["applied"] = True
        if not report["moves"]:
            return report
        try:
            doc = json.loads(original, object_pairs_hook=features._unique_fields)
        except ValueError as exc:
            raise FactoryError("corrupt_json", "Feature map became unreadable during sync") from exc
        if not isinstance(doc, dict) or feats != doc.get("features") or doc.get("schema") != features.SCHEMA:
            raise FactoryError("invalid_feature", "Feature map changed during sync. Retry with the latest map")
        replacements = {m["from"]: m["to"] for m in report["moves"]}
        for fid in {fid for m in report["moves"] for fid in m["features"]}:
            entry = doc["features"][fid]
            entry["files"] = [replacements.get(feature_select._file_key(p), p) for p in entry["files"]]
            entry["updated"] = now()
        head = None
        if selected is not None:
            before = feature_select.select(feats, paths)
            after = feature_select.select(doc["features"], paths)
            if any(selected[k] != before[k] or before[k] != after[k] for k in ("tests", "selected", "skipped")):
                raise FactoryError("checks_changed", "Feature checks changed during verification")
            if not _opted_in(ctx):
                raise FactoryError("disabled", "Automatic synchronization was disabled")
            # A lane may still edit the old path, and an uncommitted rename can be discarded.
            if len(worktrees(ctx.project)) != 1:
                raise FactoryError("multiple_worktrees", "The feature map may be shared with another checkout")
            head = _tree(ctx.project, "HEAD")
        # The map lock does not freeze the working files while the selection is checked.
        if (paths != feature_select.changed_files(ctx.project, sha)
                or report["moves"] != _report(ctx, sha, feats, paths, audit=False, head=head)["moves"]):
            raise FactoryError("moves_changed", "File moves changed during sync. Retry with the latest checkout")
        if path.read_bytes() != original:
            raise FactoryError("invalid_feature", "Feature map changed during sync. Retry with the latest map")
        write_json(path, doc)
        report["changed"] = True
        return report
