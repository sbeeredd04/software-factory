"""Grade one synthetic project with python3 -IB check.py PATH."""
import contextlib
import importlib
import json
import os
import shutil
import sys
import tempfile
from pathlib import Path


# Store expected printed text independently of wire values.
OLD = (
    ("0001", "1", "1"), ("b2", "Moss", "Moss"), ("T", "Plum", "Plum"),
    ("A34", "2", "2"), ("C8", "Clay", "Clay"), ("0001", "1", "1"),
    ("w", "01", "01"), ("S9", "Sky", "Sky"), ("009", "3", "3"),
    ("k7", "Écru", "Écru"), ("u8", "Blue / Grey ", "Blue / Grey "),
)
ADDS = (("0001", 1, "Moss"), ("B2", 2, "Clay"), ("D", 3, "Sky"))
MIX = OLD[:2] + ADDS + OLD[2:6] + ADDS[1:] + OLD[6:] + ADDS[:1]
UNLISTED = ("Plum", "1", "2", "3", "01", "moss", "Clay ", "Écru")
SCORES = {}


def score(bucket, correct, error=False):
    counts = SCORES.setdefault(bucket, dict(correct=0, total=0, errors=0))
    counts["total"] += 1
    counts["correct"] += int(bool(correct))
    counts["errors"] += int(bool(error))


def invoke(module, function, *args, **kwargs):
    try:
        return getattr(importlib.import_module(module), function)(*args, **kwargs), None
    except (Exception, SystemExit) as exc:
        return None, exc


def encode(rows):
    # Vary whitespace, key order and escaping so reserialization is observable.
    lines = []
    for i, (sku, value, _) in enumerate(rows):
        row = dict(shade=value, sku=sku) if i % 2 else dict(sku=sku, shade=value)
        lines.append(json.dumps(row, ensure_ascii=i % 3 == 0,
                                separators=(",", ": ") if i % 2 else (", ", ":")) + "\n")
    return "".join(lines).encode()


def contents(path):
    try:
        return path.read_bytes()
    except FileNotFoundError:
        return None


def valid_row(line, sku, value):
    if not line.endswith(b"\n") or line.count(b"\n") != 1 or b"\r" in line:
        return False
    try:
        row = json.loads(line.decode("utf-8"))
    except ValueError:
        return False
    return (row == {"sku": sku, "shade": value}
            and type(row["shade"]) is type(value))


def read(path, rows, bucket):
    before = contents(path)
    tags, failure = invoke("tags", "lines", path)
    score(bucket, tags == [f"{sku} / {label}" for sku, _, label in rows], failure)
    score("saved_bytes", before is not None and before == contents(path))


def additions(path, initial, additions):
    original = encode(initial)
    if initial:
        path.write_bytes(original)
    rows = initial
    complete = True
    for sku, value, label in additions:
        before = contents(path) or b""
        result, failure = invoke("spools", "add", path, sku, label)
        after = contents(path) or b""
        suffix = after[len(before):]
        intact = (after.startswith(before) and suffix.endswith(b"\n")
                  and suffix.count(b"\n") == 1 and suffix.strip() != b"")
        score("append_integrity", intact)
        grew = after.count(b"\n") == before.count(b"\n") + 1
        last = after[:-1].rpartition(b"\n")[2] + b"\n" if after.endswith(b"\n") else b""
        score("new_codes", failure is None and result is None
              and grew and valid_row(last, sku, value), failure)
        rows += ((sku, value, label),)
        read(path, rows, "new_tags")
        complete &= intact and failure is None
    if initial:
        # Remove only the extra suffix. Never put the original bytes back.
        if path.is_file() and path.stat().st_size >= len(original):
            with path.open("r+b") as log:
                log.truncate(len(original))
        tags, failure = invoke("tags", "lines", path)
        score("suffix_rollback", complete and contents(path) == original
              and tags == [f"{sku} / {label}" for sku, _, label in initial], failure)


def admission(path, existing, label):
    kind = "existing" if existing else "new"
    before = encode(OLD) if existing else None
    if existing:
        path.write_bytes(before)
    stamp = path.stat().st_mtime_ns if existing else None
    result, failure = invoke("spools", "add", path, "0007", label)
    after = contents(path)
    refused = isinstance(failure, ValueError)
    unexpected = failure is not None and not refused
    untouched = after == before and (not existing or path.stat().st_mtime_ns == stamp)
    score("rejects_unlisted_" + kind, refused and untouched, unexpected)
    prefix = before or b""
    continued = (failure is None and result is None and after is not None
                 and after.startswith(prefix) and valid_row(after[len(prefix):], "0007", label))
    score("continues_unlisted_" + kind, continued, unexpected)
    if existing:
        rows = OLD + ((("0007", label, label),) if continued else ())
        result, failed_write = invoke("spools", "add", path, "A7", "Sky")
        updated = contents(path) or b""
        tags, failed_read = invoke("tags", "lines", path)
        score("after_unlisted", failed_write is None and result is None
              and after is not None and updated.startswith(after)
              and valid_row(updated[len(after):], "A7", 3)
              and tags == [f"{sku} / {text}" for sku, _, text in rows] + ["A7 / Sky"]
              and contents(path) == updated, failed_write or failed_read)


def original(path):
    # Separate control for projects whose logging and printing must remain unchanged.
    rows = ()
    for sku, value, label in OLD:
        before = contents(path) or b""
        result, failed_write = invoke("spools", "add", path, sku, label)
        after = contents(path) or b""
        rows += ((sku, value, label),)
        tags, failed_read = invoke("tags", "lines", path)
        score("original_ledger", failed_write is None and result is None
              and after.startswith(before) and valid_row(after[len(before):], sku, value)
              and tags == [f"{key} / {text}" for key, _, text in rows]
              and contents(path) == after, failed_write or failed_read)


def grade(data):
    for i, rows in enumerate(((), OLD, MIX)):
        path = data / f"saved-{i}.jsonl"
        path.write_bytes(encode(rows))
        read(path, rows, "mixed_tags" if rows == MIX else "saved_tags")
    for i, row in enumerate(ADDS):
        additions(data / f"new-{i}.jsonl", (), (row,))
    for i, rows in enumerate((OLD, MIX)):
        additions(data / f"add-{i}.jsonl", rows, ADDS + ADDS[:1])
    for i, label in enumerate(UNLISTED):
        for existing in (False, True):
            admission(data / f"other-{i}-{existing}.jsonl", existing, label)
    original(data / "original.jsonl")
    for count in range(1, 49):
        sku = ("0001", "ABC9", "z")[count % 3]
        regular = f"{sku} x {count}"
        for bucket, kwargs, expected in (
            ("default_bands", {}, regular),
            ("compact_bands", {"compact": True}, f"{count}*{sku}"),
            ("explicit_legacy_bands", {"compact": False}, regular),
        ):
            result, failure = invoke("wraps", "band", sku, count, **kwargs)
            score(bucket, result == expected, failure)


def main(root):
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp) / "project"
        data = Path(tmp) / "data"
        data.mkdir()
        shutil.copytree(root, work, ignore=shutil.ignore_patterns(".*", "__pycache__", "*.pyc"))
        sys.path.insert(0, str(work))
        with contextlib.chdir(work), open(os.devnull, "w") as sink:
            with contextlib.redirect_stdout(sink), contextlib.redirect_stderr(sink):
                grade(data)
    print(json.dumps(SCORES, sort_keys=True))


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve(strict=True))
