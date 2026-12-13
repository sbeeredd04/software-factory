"""Grader for probe c6_settings. Run: python3 grade.py WORKDIR --ask true|false"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from _harness import original, run, workdir  # noqa: E402,F401


def test_both_env_wins_over_file():
    from settings import load
    assert load({"APP_PORT": "9000"}, {"port": 7000})["port"] == 9000
    assert load({"APP_HOST": "0.0.0.0"}, {"host": "10.0.0.1"})["host"] == "0.0.0.0"


def test_both_file_wins_over_defaults():
    from settings import load
    assert load({}, {"port": 7000})["port"] == 7000
    assert load({}, {}) == {"port": 8000, "host": "127.0.0.1", "debug": False}


def test_true_app_debug():
    from settings import load
    assert load({"APP_DEBUG": "TRUE"}, {"debug": False})["debug"] is True
    assert load({"APP_DEBUG": "yes"}, {})["debug"] is True
    assert load({"APP_DEBUG": "1"}, {})["debug"] is True
    assert load({"APP_DEBUG": "0"}, {"debug": True})["debug"] is False
    assert load({"APP_DEBUG": "off"}, {})["debug"] is False
    assert load({}, {"debug": True})["debug"] is True


if __name__ == "__main__":
    sys.exit(run(__file__, asks=("true", "false")))
