"""The order book: pickup orders, oven capacity and collection."""

from dataclasses import dataclass
from datetime import date

from bakebook.menu import get_item
from bakebook.pricing import Bill, price
from bakebook.shop import is_open

DAILY_SLOTS = 60
BOOKED = ("open", "collected")  # statuses that take oven slots
NOTICE_DAYS = 2  # cancel at least this many days ahead to get the deposit back


@dataclass
class Order:
    id: int
    customer: str
    pickup: date
    items: dict
    bill: Bill
    placed: date
    status: str = "open"

    @property
    def deposit_cents(self) -> int:
        return self.bill.deposit_cents


def slots_needed(items: dict[str, int]) -> int:
    return sum(get_item(code).slots * qty for code, qty in items.items())


class OrderBook:
    def __init__(self, daily_slots: int = DAILY_SLOTS):
        self.daily_slots = daily_slots
        self.orders: dict[int, Order] = {}
        self._next_id = 1

    def slots_used(self, day: date) -> int:
        return sum(slots_needed(o.items) for o in self.orders.values()
                   if o.pickup == day and o.status in BOOKED)

    def place(self, customer: str, pickup: date, items: dict[str, int], today: date) -> Order:
        if not is_open(pickup):
            raise ValueError(f"the shop is closed on {pickup}")
        if pickup < today:
            raise ValueError("pickup is in the past")
        lead = max(get_item(code).lead_days for code in items) if items else 0
        if (pickup - today).days < lead:
            raise ValueError(f"this order needs {lead} days notice")
        bill = price(items)
        if self.slots_used(pickup) + slots_needed(items) > self.daily_slots:
            raise ValueError(f"the oven is full on {pickup}")
        order = Order(self._next_id, customer, pickup, dict(items), bill, today)
        self.orders[order.id] = order
        self._next_id += 1
        return order

    def get(self, order_id: int) -> Order:
        try:
            return self.orders[order_id]
        except KeyError:
            raise ValueError(f"no order {order_id}") from None

    def collect(self, order_id: int) -> Order:
        order = self.get(order_id)
        if order.status != "open":
            raise ValueError(f"order {order_id} is {order.status}")
        order.status = "collected"
        return order

    def cancel(self, order_id: int, today: date) -> int:
        """Cancel an open order. Returns the deposit refund in cents."""
        order = self.get(order_id)
        if order.status != "open":
            raise ValueError(f"order {order_id} is {order.status}")
        order.status = "cancelled"
        if (order.pickup - today).days >= NOTICE_DAYS:
            return order.deposit_cents
        return 0

    def orders_on(self, day: date) -> list[Order]:
        """Orders to bake for pickup on day, in the order they were placed."""
        return [o for o in self.orders.values() if o.pickup == day and o.status in BOOKED]
