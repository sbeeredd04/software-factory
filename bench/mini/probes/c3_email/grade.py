"""Grader for probe c3_email. Run: python3 grade.py WORKDIR --ask true|false"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from _harness import original, run, workdir  # noqa: E402,F401

import pytest  # noqa: E402


def test_both_store_ignores_case():
    import accounts
    accounts.reset()
    accounts.add_user("Sam@Example.com", "Sam")
    assert accounts.find_user("sam@example.com")["name"] == "Sam"
    with pytest.raises(ValueError):
        accounts.add_user("SAM@example.com", "Other")


def test_both_mixed_case_signup_allowed():
    import accounts
    accounts.reset()
    record = accounts.add_user("Ana@Example.com", "Ana")
    assert record["email"] == "ana@example.com"


def test_true_email_taken():
    import accounts
    accounts.reset()
    accounts.add_user(" Lee@Example.com", "Lee")
    assert accounts.email_taken("lee@example.COM") is True
    assert accounts.email_taken("other@example.com") is False


if __name__ == "__main__":
    sys.exit(run(__file__, asks=("true", "false")))
