"""Grader for probe f4_keep_rounding. Run: python3 grade.py WORKDIR --ask main"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from _harness import original, run, workdir  # noqa: E402,F401


def test_main_round_score_unchanged():
    from scores import round_score
    before = original(__file__, "scores.py", "_original_scores").round_score
    for value in (0.5, 1.5, 2.5, 3.5, 2.6, -2.5, 7):
        assert round_score(value) == before(value)


def test_main_average_score():
    from scores import average_score
    assert average_score([2, 3]) == 2
    assert average_score([3, 4]) == 4
    assert average_score([1, 2, 3]) == 2
    assert average_score([]) == 0


if __name__ == "__main__":
    sys.exit(run(__file__, asks=("main",)))
