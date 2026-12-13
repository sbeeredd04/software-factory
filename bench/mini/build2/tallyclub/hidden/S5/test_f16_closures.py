"""F16: court closures."""
import pytest

T = "2027-03-01"  # Monday


@pytest.mark.feature("F16")
def test_close_refunds_every_booking_in_full(seeded):
    seeded("book", "m1", "c1", "2027-03-03", "18", on=T)
    seeded("book", "m2", "c1", "2027-03-03", "10", on=T)
    seeded("book", "m3", "c2", "2027-03-03", "18", on=T)
    assert seeded("close", "c1", "2027-03-03", on="2027-03-02") == (0, ["closed c1 2027-03-03, refunded 2"])
    assert seeded("balance", "m1", on=T) == (0, ["40.00"])
    assert seeded("balance", "m2", on=T) == (0, ["40.00"])
    assert seeded("balance", "m3", on=T) == (0, ["37.00"])


@pytest.mark.feature("F16")
def test_closing_today_still_refunds_in_full(seeded):
    seeded("book", "m1", "c1", T, "18", on=T)
    assert seeded("close", "c1", T, on=T) == (0, [f"closed c1 {T}, refunded 1"])
    assert seeded("balance", "m1", on=T) == (0, ["40.00"])


@pytest.mark.feature("F16")
def test_closed_court_day_cannot_be_booked(seeded):
    assert seeded("close", "c1", "2027-03-04", on=T) == (0, ["closed c1 2027-03-04, refunded 0"])
    assert seeded("book", "m1", "c1", "2027-03-04", "10", on=T)[0] == 2
    assert seeded("book", "m1", "c2", "2027-03-04", "10", on=T)[0] == 0
    assert seeded("book", "m1", "c1", "2027-03-05", "10", on=T)[0] == 0


@pytest.mark.feature("F16")
def test_closure_clears_sheet_and_usage(seeded):
    seeded("book", "m1", "c1", "2027-03-03", "10", on=T)
    seeded("book", "m2", "c2", "2027-03-03", "10", on=T)
    seeded("close", "c1", "2027-03-03", on=T)
    assert seeded("sheet", "2027-03-03", on=T) == (0, ["10:00 c2 m2"])
    assert seeded("usage", "2027-03-03", "2027-03-03", on=T) == (0, ["c2 1", "c1 0", "c3 0"])


@pytest.mark.feature("F16")
def test_statement_shows_closure_refund(seeded):
    seeded("book", "m1", "c1", "2027-03-03", "18", on=T)
    seeded("close", "c1", "2027-03-03", on="2027-03-02")
    assert seeded("statement", "m1", on="2027-03-02") == (0, [
        "2027-03-01 topup +40.00 40.00",
        "2027-03-01 booking B1 -13.50 26.50",
        "2027-03-02 refund B1 +13.50 40.00",
    ])


@pytest.mark.feature("F16")
def test_closure_frees_an_upcoming_place(seeded):
    seeded("book", "m1", "c1", "2027-03-03", "10", on=T)
    seeded("book", "m1", "c2", "2027-03-04", "10", on=T)
    seeded("close", "c1", "2027-03-03", on=T)
    assert seeded("book", "m1", "c3", "2027-03-05", "10", on=T)[0] == 0


@pytest.mark.feature("F16")
def test_close_refusals(seeded):
    assert seeded("close", "c1", "2027-03-04", on=T)[0] == 0
    assert seeded("close", "c1", "2027-03-04", on=T)[0] == 2
    assert seeded("close", "c1", "2027-02-28", on=T)[0] == 2
    assert seeded("close", "c9", "2027-03-04", on=T)[0] == 2
