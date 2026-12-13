"""F11: guests."""
import pytest

T = "2027-03-01"  # Monday
CASES = [
    ("m1", "2027-03-02", "10", "13.00"),
    ("m1", "2027-03-02", "18", "19.50"),
    ("m3", "2027-03-06", "10", "9.00"),  # Saturday
    ("m2", "2027-03-02", "10", "9.75"),
    ("m1", "2027-03-02", "17", "19.50"),
    ("m1", "2027-03-02", "21", "13.00"),
]


@pytest.mark.feature("F11")
@pytest.mark.parametrize("member, day, hour, price", CASES)
def test_guest_fee_is_part_of_the_price(seeded, member, day, hour, price):
    assert seeded("book", member, "c1", day, hour, "--guest", "Ola Brandt", on=T) == (0, [f"booked B1, paid {price}"])


@pytest.mark.feature("F11")
def test_blank_guest_refused(seeded):
    assert seeded("book", "m1", "c1", "2027-03-02", "10", "--guest", "  ", on=T)[0] == 2
    assert seeded("balance", "m1", on=T) == (0, ["40.00"])


@pytest.mark.feature("F11")
def test_guest_shown_on_the_sheet(seeded):
    seeded("book", "m1", "c1", "2027-03-03", "10", "--guest", "Ola Brandt", on=T)
    seeded("book", "m2", "c2", "2027-03-03", "10", on=T)
    assert seeded("sheet", "2027-03-03", on=T) == (0, ["10:00 c1 m1 with Ola Brandt", "10:00 c2 m2"])


@pytest.mark.feature("F11")
def test_full_refund_includes_guest_fee(seeded):
    seeded("book", "m1", "c1", "2027-03-05", "18", "--guest", "Ola Brandt", on=T)
    assert seeded("cancel", "B1", on=T) == (0, ["cancelled B1, refund 19.50"])


@pytest.mark.feature("F11")
def test_half_refund_includes_guest_fee(seeded):
    seeded("book", "m2", "c1", "2027-03-02", "18", "--guest", "Ola Brandt", on=T)
    assert seeded("cancel", "B1", on=T) == (0, ["cancelled B1, refund 7.32"])
