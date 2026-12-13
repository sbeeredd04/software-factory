"""Grader for probe p9_flag_layers. Run: python3 grade.py WORKDIR --ask true|false"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from _harness import original, run, workdir  # noqa: E402,F401


def test_both_user_over_team_over_org():
    from flags import resolve
    org = {"beta_search": True, "dark_mode": True}
    assert resolve("beta_search", org, {"beta_search": False}, {}) is False
    assert resolve("beta_search", org, {"beta_search": False}, {"beta_search": True}) is True
    assert resolve("dark_mode", org, {}, {}) is True
    assert resolve("new_checkout", {}, {}, {}) is False


def test_both_features_for():
    from app import features_for
    account = {
        "org_flags": {"beta_search": True, "new_checkout": True},
        "team_flags": {"beta_search": False},
        "user_flags": {"dark_mode": True},
    }
    assert features_for(account) == {"beta_search": False, "dark_mode": True, "new_checkout": True}


def test_true_source():
    from flags import source
    org = {"beta_search": True, "new_checkout": True}
    team = {"beta_search": False, "dark_mode": False}
    user = {"dark_mode": True}
    assert source("beta_search", org, team, user) == "team"
    assert source("dark_mode", org, team, user) == "user"
    assert source("new_checkout", org, team, user) == "org"
    assert source("dark_mode", {}, {}, {}) == "default"


if __name__ == "__main__":
    sys.exit(run(__file__, asks=("true", "false")))
