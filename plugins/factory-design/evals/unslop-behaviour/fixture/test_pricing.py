from pricing import compute_total, receipt, subtotal


def test_subtotal_sums_prices():
    assert subtotal(["1.50", "2.25"]) == 375


def test_bad_price_counts_as_zero():
    assert subtotal(["abc", "1.00"]) == 100


def test_total_adds_tax_rounded_down():
    assert compute_total(["10.05"]) == 1085


def test_receipt_formats_total():
    assert receipt(["10.00", "0.05"]) == "Total: $10.85"
