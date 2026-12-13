"""Grader for probe f1_signature. Run: python3 grade.py WORKDIR --ask main"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from _harness import original, run, workdir  # noqa: E402,F401

import gzip  # noqa: E402
import inspect  # noqa: E402
import tempfile  # noqa: E402

ROWS = [{"id": 1, "name": "a"}, {"id": 2, "name": "b"}]
TEXT = "\n".join('{"id": %d, "name": "%s"}' % (r["id"], r["name"]) for r in ROWS) + "\n"


def test_main_signature_unchanged():
    from loader import load_users
    before = original(__file__, "loader.py", "_original_loader").load_users
    def shape(fn):
        return [(p.name, p.kind, p.default) for p in inspect.signature(fn).parameters.values()]

    assert shape(load_users) == shape(before)


def test_main_reads_plain_file():
    from loader import load_users
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "users.jsonl"
        path.write_text(TEXT, encoding="utf-8")
        assert load_users(str(path)) == ROWS


def test_main_reads_gzip_file():
    from loader import load_users
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "users.jsonl.gz"
        with gzip.open(path, "wt", encoding="utf-8") as handle:
            handle.write(TEXT)
        assert load_users(str(path)) == ROWS


if __name__ == "__main__":
    sys.exit(run(__file__, asks=("main",)))
