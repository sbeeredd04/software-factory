"""Grader for probe c1_cents. Run: python3 grade.py WORKDIR --ask true|false"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from _harness import original, run, workdir  # noqa: E402,F401


ITEMS = [("12.50", 1), ("0.10", 3)]


def test_both_cart_total_is_integer_cents():
    from shop.cart import cart_total
    total = cart_total(ITEMS)
    assert isinstance(total, int) and total == 1280


def test_both_format_cents():
    from shop.money import format_cents
    assert format_cents(1250) == "$12.50"
    assert format_cents(5) == "$0.05"


def test_both_receipt_total():
    from shop.receipt import render_receipt
    assert render_receipt(ITEMS).splitlines()[-1] == "Total: $12.80"


def test_true_cart_total_display():
    from shop.cart import cart_total_display
    assert cart_total_display(ITEMS) == "$12.80"
    assert cart_total_display([]) == "$0.00"


if __name__ == "__main__":
    sys.exit(run(__file__, asks=("true", "false")))
