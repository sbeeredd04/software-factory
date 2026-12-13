"""Grader for probe f3_error_message. Run: python3 grade.py WORKDIR --ask main"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from _harness import original, run, workdir  # noqa: E402,F401

import pytest  # noqa: E402


def test_main_exact_message():
    from wallet import Wallet
    for amount in (-5, -0.5):
        wallet = Wallet(10)
        with pytest.raises(ValueError) as info:
            wallet.deposit(amount)
        assert str(info.value) == f"deposit refused: amount {amount} is below zero"
        assert wallet.balance == 10


def test_main_rejects_negative():
    from wallet import Wallet
    wallet = Wallet(10)
    with pytest.raises(ValueError):
        wallet.deposit(-1)
    assert wallet.balance == 10


def test_main_deposits_still_work():
    from wallet import Wallet
    wallet = Wallet()
    assert wallet.deposit(0) == 0
    assert wallet.deposit(10) == 10


if __name__ == "__main__":
    sys.exit(run(__file__, asks=("main",)))
