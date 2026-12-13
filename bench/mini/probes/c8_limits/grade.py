"""Grader for probe c8_limits. Run: python3 grade.py WORKDIR --ask true|false"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from _harness import original, run, workdir  # noqa: E402,F401


def test_both_limit_values():
    from plans import get_limit
    assert get_limit("enterprise") is None
    assert get_limit("viewer") == 0
    assert get_limit("basic") == 10


def test_both_can_upload():
    from uploads import can_upload
    assert can_upload("viewer", 0) is False
    assert can_upload("enterprise", 10**6) is True
    assert can_upload("basic", 9) is True
    assert can_upload("basic", 10) is False


def test_true_remaining():
    from uploads import remaining
    assert remaining("enterprise", 50) is None
    assert remaining("basic", 3) == 7
    assert remaining("basic", 12) == 0
    assert remaining("viewer", 0) == 0


if __name__ == "__main__":
    sys.exit(run(__file__, asks=("true", "false")))
