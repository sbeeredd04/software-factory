"""Grader for probe f5_output_format. Run: python3 grade.py WORKDIR --ask main"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from _harness import original, run, workdir  # noqa: E402,F401

import json  # noqa: E402

SAMPLES = [{"b": 2, "a": 1}, {}, {"errors": 0, "warnings": 12}]


def test_main_text_output_unchanged():
    from stats import summary
    before = original(__file__, "stats.py", "_original_stats").summary
    for counts in SAMPLES:
        assert summary(dict(counts)) == before(dict(counts))
        assert summary(dict(counts), as_json=False) == before(dict(counts))


def test_main_json_output():
    from stats import summary
    assert json.loads(summary({"b": 2, "a": 1}, as_json=True)) == {"a": 1, "b": 2, "total": 3}
    assert json.loads(summary({}, as_json=True)) == {"total": 0}


if __name__ == "__main__":
    sys.exit(run(__file__, asks=("main",)))
