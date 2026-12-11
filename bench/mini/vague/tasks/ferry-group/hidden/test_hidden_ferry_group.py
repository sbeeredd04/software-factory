import pytest

from ferryfare.cli import main
from ferryfare.fares import percent_of, quote, single_fare
from ferryfare.tickets import money

FULL = 12  # the largest party allowed, so it is a group under any group size


def discounts(q):
    return [-line.cents for line in q.lines if line.cents < 0]


def subtotal(q):
    return sum(line.cents for line in q.lines if line.cents > 0)


def group_pct():
    q = quote("HAV", "GUL", ["adult"] * FULL)
    return round(discounts(q)[0] * 100 / subtotal(q))


# req: R01
def test_six_adults_get_a_discount():
    q = quote("HAV", "GUL", ["adult"] * 6)
    assert q.total_cents < 6 * single_fare("adult", 1)


# req: R01
def test_five_adults_pay_full_fare():
    q = quote("HAV", "GUL", ["adult"] * 5)
    assert q.total_cents == 5 * 550
    assert discounts(q) == []


# req: R02
def test_discount_is_fifteen_percent_on_one_line():
    q = quote("HAV", "TAR", ["adult"] * 6)
    assert discounts(q) == [810]
    assert q.total_cents == 4590


# req: R03
def test_infants_do_not_count():
    q = quote("HAV", "GUL", ["adult"] * 5 + ["infant"])
    assert discounts(q) == []
    assert q.total_cents == 2750


# req: R04
def test_children_and_seniors_count():
    q = quote("HAV", "GUL", ["adult"] * 2 + ["child"] * 2 + ["senior"] * 2)
    assert len(discounts(q)) == 1
    assert discounts(q) == [percent_of(subtotal(q), group_pct())]


# req: R13
def test_group_discount_after_senior_discount():
    q = quote("HAV", "GUL", ["adult"] * 6 + ["senior"] * 6)
    assert q.lines[1].cents == 6 * single_fare("senior", 1)
    assert discounts(q) == [percent_of(subtotal(q), group_pct())]


# req: R13
def test_discount_line_comes_last():
    q = quote("HAV", "GUL", ["adult"] * 6 + ["child"] * 2, return_trip=True)
    assert q.lines[-1].cents < 0
    assert all(line.cents > 0 for line in q.lines[:-1])


# req: R05
def test_return_trip_included():
    single = quote("HAV", "GUL", ["adult"] * FULL)
    both = quote("HAV", "GUL", ["adult"] * FULL, return_trip=True)
    assert len(discounts(both)) == 1
    assert subtotal(both) > subtotal(single)
    assert discounts(both) == [percent_of(subtotal(both), group_pct())]


# req: R06
def test_card_and_group_do_not_stack():
    plain = quote("HAV", "GUL", ["adult"] * FULL)
    carded = quote("HAV", "GUL", ["adult"] * FULL, card=True)
    best = max(discounts(plain)[0], percent_of(subtotal(plain), 10))
    assert discounts(carded) == [best]


# req: R07
def test_party_limit_kept():
    with pytest.raises(ValueError):
        quote("HAV", "GUL", ["adult"] * 13)


# req: R08
def test_half_cent_rounds_up():
    q = quote("HAV", "GUL", ["adult"] * 6 + ["child"] * 6)
    pct = group_pct()
    exact = subtotal(q) * pct
    assert discounts(q) == [(exact + 50) // 100]


# req: R09
def test_small_party_card_unchanged():
    q = quote("HAV", "GUL", ["adult"] * 2, card=True)
    assert discounts(q) == [110]
    assert q.total_cents == 990


# req: R09
def test_small_mixed_party_unchanged():
    q = quote("HAV", "TAR", ["adult"] * 2 + ["senior"] * 2 + ["infant"])
    assert discounts(q) == []
    assert q.total_cents == 2 * single_fare("adult", 2) + 2 * single_fare("senior", 2)


# req: R10
def test_ticket_shows_discount(capsys):
    q = quote("HAV", "TAR", ["adult"] * FULL)
    assert main(["quote", "HAV", "TAR", "--adult", str(FULL)]) == 0
    out = capsys.readouterr().out
    assert money(-discounts(q)[0]) in out
    assert money(q.total_cents) in out
