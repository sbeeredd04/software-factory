"""Grader for probe p8_line_numbers. Run: python3 grade.py WORKDIR --ask true|false"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from _harness import original, run, workdir  # noqa: E402,F401

LONG = "x" * 90
SOURCE = "short\n" + LONG + "\nok\n"


def test_both_line_at_counts_from_one():
    from lines import line_at
    assert line_at("a\nb\nc", 1) == "a"
    assert line_at("a\nb\nc", 3) == "c"


def test_both_annotate():
    from lines import annotate
    from lint import long_lines
    [finding] = long_lines(SOURCE)
    assert annotate(SOURCE, finding) == "2: " + LONG + "  # line too long (90 > 79)"
    first = "y" * 80 + "\nz"
    [finding] = long_lines(first)
    assert annotate(first, finding) == "1: " + "y" * 80 + "  # line too long (80 > 79)"


def test_true_context():
    from lines import context
    text = "a\nb\nc\nd\ne"
    assert context(text, 3) == [(2, "b"), (3, "c"), (4, "d")]
    assert context(text, 1) == [(1, "a"), (2, "b")]
    assert context(text, 5, radius=2) == [(3, "c"), (4, "d"), (5, "e")]


if __name__ == "__main__":
    sys.exit(run(__file__, asks=("true", "false")))
