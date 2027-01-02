"""Project exact, unique file moves onto existing declarations. Never infer behavior."""
from __future__ import annotations

import hashlib
import io
import json
import os
import re
import stat
from collections import Counter, defaultdict
from collections.abc import Callable, Iterator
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


def _blocker_index(feats: dict) -> Callable[[str, str], Iterator[str]]:
    """Index declarations once per report. Only strict file owners can move with the source."""
    declarations = defaultdict(list)
    tests = []
    for fid, entry in feats.items():
        for pattern in entry.get("files", ()):
            _, strict, key = feature_select._file_spellings(pattern)
            declarations[key].append((fid, strict))
        for pattern in entry.get("reads", []) + entry.get("writes", []):
            declarations[feature_select._file_key(pattern)].append((fid, None))
        tests.extend((fid, command) for command in entry.get("tests", ()))
    links = feature_select._link_index(sorted(declarations))

    def blockers(old: str, new: str) -> Iterator[str]:
        for path in (old, new):
            for key in links(path):
                for fid, strict in declarations[key]:
                    if strict != old:
                        yield fid
        for fid, command in tests:
            if old in command:
                yield fid

    return blockers


def _tree(root: Path, ref: str) -> dict:
    tree = {}
    for row in fair_base._git(root, "ls-tree", "-rlz", "--end-of-options", ref).split("\0"):
        if row:
            meta, path = row.split("\t", 1)
            mode, _, oid, size = meta.split()
            tree[path] = (oid, mode, size)
    return tree


def _last_touches(root: Path, base: str, paths: set[str]) -> dict:
    """Share a last-touch lookup only for paths changed in that commit."""
    log = ("--literal-pathspecs", "log", "-1", "--full-history", "--first-parent", "--no-show-signature")
    names = sorted(paths)
    result = {}
    for start in range(0, len(names), 128):
        pending = names[start:start + 128]
        while len(pending) > 1 and sum(len(os.fsencode(p)) + 1 for p in pending) <= 32768:
            try:
                row = fair_base._git(root, *log, "--format=%H %P", "--name-only", "--relative", "-z",
                                     "--no-renames", "--end-of-options", base, "--", *pending)
            except (FactoryError, OSError):
                break
            header, _, body = row.partition("\0\n")
            revisions = tuple(header.split())
            touched = set(body[:-1].split("\0"))
            if len(revisions) != 2 or not body.endswith("\0") or not touched.issubset(pending):
                break
            result.update(dict.fromkeys(touched, revisions))
            pending = [name for name in pending if name not in touched]

        # Single paths, merges and uncertain diffs use the original per-path history.
        for name in pending:
            row = fair_base._git(root, *log, "--format=%H %P", "--no-patch", "--end-of-options", base, "--", name)
            result[name] = tuple(row.split())
    return result


_MAP = f".factory/{features.MAP_NAME}"


def _map_blobs(root: Path, commit: str, base: str, trees: tuple[dict, ...]) -> set[str]:
    """Prove the entire sequence, including a retirement followed by an identical restoration."""
    snapshots = [tree.get(_MAP) for tree in trees]
    if any(not item or item[1] not in ("100644", "100755") for item in snapshots):
        return set()
    blobs = {item[0] for item in snapshots}
    if commit == base:
        return blobs
    scope = ("--first-parent", "--full-history", "--end-of-options", f"{commit}..{base}", "--", _MAP)
    if not fair_base._git(root, "rev-list", "-1", *scope):
        return blobs if snapshots[1] == snapshots[-1] else set()
    changes = fair_base._git(root, "log", "--raw", "--no-abbrev", "--no-renames", "--no-show-signature",
                             "--no-ext-diff", "--no-color", "--relative", "--format=%P", "-z", *scope)
    # Follow each map blob backwards. A merge, missing snapshot or change of file kind breaks the chain.
    tip = snapshots[-1][0]
    separator = f"\0{_MAP}\0"
    for change in changes.split(separator)[:-1]:
        fields = change.split()
        if (len(fields) != 6 or fields[1] not in (":100644", ":100755")
                or fields[2] not in ("100644", "100755") or fields[4] != tip or fields[5] != "M"):
            return set()
        tip = fields[3]
        blobs.add(tip)
    return blobs if changes.endswith(separator) and tip == snapshots[1][0] else set()


def _declarations(stream: io.BytesIO, oid: str) -> dict:
    """Only ownership and data paths can constrain the match. Even a reader may have retargeted its test."""
    header = stream.readline().split()
    if len(header) != 3 or header[:2] != [oid.encode(), b"blob"] or not header[2].isdigit():
        return {}
    try:
        doc = json.loads(stream.read(int(header[2])))
    except (ValueError, RecursionError):
        return {}
    if stream.read(1) != b"\n" or not isinstance(doc, dict) or doc.get("schema") != features.SCHEMA:
        return {}
    items = doc.get("features")
    if not isinstance(items, dict) or not all(isinstance(entry, dict) for entry in items.values()):
        return {}
    paths = {fid: {key: entry.get(key, []) for key in ("files", "reads", "writes")} for fid, entry in items.items()}
    if any(not isinstance(v, list) or not all(isinstance(p, str) for p in v) for row in paths.values() for v in row.values()):
        return {}
    return paths


def _continuous(root: Path, blobs: set[str], candidates: dict, owners: dict) -> dict:
    """Check distinct map versions in bounded groups, once per move rather than once per path."""
    from factory_cli import binding

    if not blobs:
        return {}
    kept = {old: owners[old] for old in candidates.values()}
    ids = sorted(blobs)
    for i in range(0, len(ids), 16):
        group = ids[i:i + 16]
        raw = binding._git(root, "cat-file", "--batch", stdin="".join(oid + "\n" for oid in group).encode())
        stream = io.BytesIO(raw)
        for oid in group:
            entries = _declarations(stream, oid)
            blockers = _blocker_index(entries)
            for new, old in candidates.items():
                if not kept[old]:
                    continue
                if next(blockers(old, new), None) is not None:
                    kept[old] = set()
                else:
                    kept[old] = {fid for fid in kept[old]
                                 if any(feature_select._file_key(p) == old for p in entries.get(fid, {}).get("files", []))}
            if not any(kept.values()):
                return {}
    return kept


def base_moves(root: Path, base: str, feats: dict, declared: dict, unmatched: list[str]) -> dict:
    """Find checks left behind by exact moves. Only current declarations can supply commands."""
    # Search by missing source, not the latest edit among all destinations. Adding a second
    # unrelated edit must not erase a check. Group files moved together for the uniqueness proof.
    owners = defaultdict(set)
    for fid, entry in feats.items():
        for name in entry.get("files", ()):
            old = feature_select._file_key(name)
            if name in declared.get(fid, ()) and _literal(old):
                owners[old].add(fid)
    if not owners:
        return {}
    tracked = set(fair_base._git(root, "ls-tree", "-rz", "--name-only", "--end-of-options", base).split("\0"))
    missing = owners.keys() - tracked
    if not missing or tracked.isdisjoint(unmatched):
        return {}
    # A root or shallow boundary cannot prove a move from an earlier snapshot.
    try:
        parents = fair_base._git(root, "rev-list", "--parents", "-n", "1", "--end-of-options", base, "--")
    except (FactoryError, OSError):
        parents = ""
    ids = parents.split()
    oid = r"[0-9a-f]{40}(?:[0-9a-f]{24})?"
    if ids and all(re.fullmatch(oid, part) for part in ids):
        if len(ids) == 1:
            return {}
        base = ids[0]
    elif not re.fullmatch(oid, base):
        base = fair_base._git(root, "rev-parse", "--verify", "--end-of-options", f"{base}^{{commit}}").strip()
    current = _tree(root, base)
    counts = Counter(oid for oid, _, _ in current.values())
    changed = {current[name][0]: name for name in unmatched if name in current and _literal(name)}
    if not changed:
        return {}

    groups = defaultdict(list)
    for old, revisions in _last_touches(root, base, missing).items():
        if len(revisions) == 2:
            groups[revisions].append(old)

    blockers = _blocker_index(feats)
    moved = {}
    for (commit, parent), names in sorted(groups.items()):
        before = _tree(root, parent)
        after = current if commit == base else _tree(root, commit)
        sources = Counter(oid for oid, _, _ in before.values())
        targets = Counter(oid for oid, _, _ in after.values())
        candidates = {}
        for old in sorted(names):
            if old not in before or old in after:
                continue
            oid, mode, size = before[old]
            new = changed.get(oid)
            if (not new or new in before or mode not in ("100644", "100755") or size == "0"
                    or after.get(new) != before[old] or current[new] != before[old]
                    or sources[oid] != 1 or targets[oid] != 1 or counts[oid] != 1
                    or next(blockers(old, new), None) is not None):
                continue
            candidates[new] = old
        # Equal bytes can belong to a replacement after a deletion. Require continuity.
        if commit != base:
            latest = _last_touches(root, base, set(candidates))
            candidates = {new: old for new, old in candidates.items() if latest[new][:1] == (commit,)}
        if candidates:
            blobs = _map_blobs(root, commit, base, (before, after, current))
            held = _continuous(root, blobs, candidates, owners)
            for new, old in candidates.items():
                for fid in held.get(old, ()):
                    moved.setdefault(fid, {"kind": "base_move", "from": old, "path": new})
    return moved


def _moves(root: Path, base: str, feats: dict, review: dict, audit: bool, head: dict | None = None,
           details: dict | None = None) -> list[dict]:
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
    find_blockers = None
    for old, (oid, mode, _) in sorted(candidates.items()):
        if counts[oid] != 1 or len(copies[oid]) != 1:
            review[old] = "ambiguous" if counts[oid] > 1 or copies[oid] else "missing_or_edited"
            if details is not None and counts[oid] == 1 and len(copies[oid]) > 1:
                paths = sorted(name for name, new_mode in copies[oid] if new_mode == mode and name not in tree)
                if len(paths) > 1:
                    details.setdefault("splits", []).append(
                        {"from": old, "candidates": paths, "features": sorted(owners[old])})
            continue
        new, new_mode = copies[oid][0]
        if new in tree or mode != new_mode:
            review[old] = "conflict"
            continue
        if find_blockers is None:
            find_blockers = _blocker_index(feats)
        blockers = find_blockers(old, new)
        # Selection only needs the first conflict. A manual sync names every blocker.
        first = next(blockers, None)
        if first is not None:
            if details is not None:
                details.setdefault("conflicts", []).append(
                    {"from": old, "to": new, "features": sorted({first, *blockers})})
            review[old] = "conflict"
            continue
        if head is not None and (old in head or head.get(new) != tree[old]):
            raise FactoryError("uncommitted", "The exact move is not in HEAD")
        moves.append({"from": old, "to": new, "features": sorted(owners[old])})
        del review[old], review[new]
    return moves


def _report(ctx: Context, base: str, feats: dict, paths: list[str], *, audit: bool,
            head: dict | None = None, explain: bool = False) -> dict:
    review = {name: _inspect(ctx.project, name) for name in sorted(set(paths))}
    details = {}
    moves = []
    if audit or "missing" in review.values():
        moves = _moves(ctx.project, base, feats, review, audit, head, details if explain else None)
    report = {"base": base, "moves": moves, "changed": False, "applied": False,
              "review": [{"path": name, "reason": review[name]} for name in sorted(review)]}
    return {**report, **details}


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
        return _report(ctx, sha, features.load(ctx) or {}, feature_select.changed_files(ctx.project, sha),
                       audit=True, explain=True)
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
        report = _report(ctx, sha, feats, paths, audit=True, explain=selected is None)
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
            before = feature_select.select_at(ctx, sha, feats, paths)
            after = feature_select.select_at(ctx, sha, doc["features"], paths)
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
