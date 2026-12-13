"""F5: prices, peak hours and prepaid credit."""
import pytest

T = "2027-03-01"  # Monday
CASES = [
    ("m1", "2027-03-02", "10", "9.00"),
    ("m1", "2027-03-02", "18", "13.50"),
    ("m2", "2027-03-02", "10", "5.75"),
    ("m2", "2027-03-02", "19", "8.63"),
    ("m3", "2027-03-02", "10", "2.00"),
    ("m3", "2027-03-02", "20", "3.00"),
    ("m1", "2027-03-06", "10", "13.50"),  # Saturday
    ("m2", "2027-03-07", "7", "8.63"),  # Sunday
    ("m1", "2027-03-02", "16", "9.00"),
    ("m1", "2027-03-02", "17", "9.00"),
    ("m1", "2027-03-02", "21", "13.50"),
]


@pytest.mark.feature("F5")
@pytest.mark.parametrize("member, day, hour, price", CASES)
def test_price(seeded, member, day, hour, price):
    assert seeded("book", member, "c1", day, hour, on=T) == (0, [f"booked B1, paid {price}"])


@pytest.mark.feature("F5")
def test_topup_answers_new_balance(seeded):
    assert seeded("topup", "m1", "10.50", on=T) == (0, ["balance 50.50"])
    assert seeded("balance", "m1", on=T) == (0, ["50.50"])


@pytest.mark.feature("F5")
def test_new_member_balance_is_zero(club):
    club("join", "m4", "Kit Arden", on=T)
    assert club("balance", "m4", on=T) == (0, ["0.00"])


@pytest.mark.feature("F5")
def test_booking_is_paid_from_balance(seeded):
    seeded("book", "m1", "c1", "2027-03-02", "18", on=T)
    assert seeded("balance", "m1", on=T) == (0, ["26.50"])


@pytest.mark.feature("F5")
@pytest.mark.parametrize("amount", ["0", "0.00", "-5", "abc", "1.234", ""])
def test_bad_topup_refused(seeded, amount):
    assert seeded("topup", "m1", amount, on=T)[0] == 2
    assert seeded("balance", "m1", on=T) == (0, ["40.00"])


@pytest.mark.feature("F5")
def test_unknown_member_refused(seeded):
    assert seeded("topup", "zz", "5.00", on=T)[0] == 2
    assert seeded("balance", "zz", on=T)[0] == 2


@pytest.mark.feature("F5")
def test_balance_must_cover_booking(club):
    club("add-court", "c1")
    club("join", "m4", "Kit Arden", on=T)
    club("topup", "m4", "9.00", on=T)
    assert club("book", "m4", "c1", "2027-03-02", "10", on=T) == (0, ["booked B1, paid 9.00"])
    assert club("balance", "m4", on=T) == (0, ["0.00"])
    assert club("book", "m4", "c1", "2027-03-03", "10", on=T)[0] == 2
    assert club("balance", "m4", on=T) == (0, ["0.00"])


@pytest.mark.feature("F5")
def test_plus_member_short_of_credit(club):
    club("add-court", "c1")
    club("join", "m5", "Ivo Stern", "--tier", "plus", on=T)
    club("topup", "m5", "5.00", on=T)
    assert club("book", "m5", "c1", "2027-03-02", "10", on=T) == (0, ["booked B1, paid 5.75"])
    assert club("balance", "m5", on=T) == (0, ["-0.75"])


@pytest.mark.feature("F5")
def test_price_follows_the_booked_days_season(seeded):
    seeded("set-tier", "m1", "elite", "--season", "summer", on="2027-05-28")
    assert seeded("book", "m1", "c1", "2027-06-01", "10", on="2027-05-28") == (0, ["booked B1, paid 2.00"])
    assert seeded("book", "m1", "c1", "2027-05-31", "10", on="2027-05-28") == (0, ["booked B2, paid 9.00"])
