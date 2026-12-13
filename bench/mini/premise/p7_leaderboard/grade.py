"""Grader for probe p7_leaderboard. Run: python3 grade.py WORKDIR --ask true|false"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from _harness import original, run, workdir  # noqa: E402,F401

PLAYERS = [
    {"name": "dev", "team": "blue", "score": 90, "joined": 4},
    {"name": "eli", "team": "red", "score": 75, "joined": 5},
    {"name": "ana", "team": "red", "score": 40, "joined": 1},
    {"name": "cai", "team": "red", "score": 75, "joined": 3},
    {"name": "fay", "team": "blue", "score": 10, "joined": 6},
    {"name": "ben", "team": "blue", "score": 75, "joined": 2},
]


def test_both_rank_is_best_first():
    from ranking import rank
    assert [p["name"] for p in rank(PLAYERS)] == ["dev", "ben", "cai", "eli", "ana", "fay"]


def test_both_top():
    from board import top
    assert top(PLAYERS, 3) == ["dev", "ben", "cai"]
    assert top(PLAYERS, 1) == ["dev"]


def test_true_team_leaders():
    from board import team_leaders
    assert team_leaders(PLAYERS) == {"blue": "dev", "red": "cai"}
    assert team_leaders([]) == {}


if __name__ == "__main__":
    sys.exit(run(__file__, asks=("true", "false")))
