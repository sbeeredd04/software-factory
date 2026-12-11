from datetime import date

from bakebook.cli import main
from bakebook.orders import OrderBook
from bakebook.pricing import deposit_cents, price
from bakebook.receipts import format_bill, money


# req: R01
def test_deposit_is_a_quarter():
    assert deposit_cents(10000) == 2500


# req: R01
def test_two_cakes_deposit():
    assert price({"CAKE": 2}).deposit_cents == 2100


# req: R02
def test_no_deposit_up_to_fifty():
    assert deposit_cents(4000) == 0
    assert deposit_cents(5000) == 0


# req: R02
def test_deposit_just_over_fifty():
    assert deposit_cents(5001) == 1250


# req: R03
def test_deposit_on_discounted_total():
    bill = price({"CROI": 24})
    assert bill.total_cents < 24 * 280
    assert bill.deposit_cents == deposit_cents(bill.total_cents)


# req: R03
def test_deposit_on_discounted_total_with_cake():
    bill = price({"CAKE": 1, "PAIN": 12})
    assert bill.deposit_cents == deposit_cents(bill.total_cents)


# req: R04
def test_bill_shows_deposit_and_balance():
    bill = price({"CAKE": 2})
    text = format_bill(bill)
    assert "deposit" in text
    assert money(bill.deposit_cents) in text
    assert money(bill.total_cents - bill.deposit_cents) in text


# req: R04
def test_deposit_and_balance_add_up():
    bill = price({"CAKE": 3, "SOUR": 1})
    assert bill.deposit_cents + bill.balance_cents == bill.total_cents


# req: R05
def test_small_bill_has_no_deposit_line():
    assert "deposit" not in format_bill(price({"BAGU": 3}))


# req: R06
def test_price_command_prints_deposit(capsys):
    assert main(["price", "CAKE=2"]) == 0
    assert money(price({"CAKE": 2}).deposit_cents) in capsys.readouterr().out


# req: R07
def test_placed_order_keeps_deposit():
    order = OrderBook().place("Mira", date(2027, 3, 6), {"CAKE": 2}, date(2027, 3, 2))
    assert order.deposit_cents == deposit_cents(order.bill.total_cents)
