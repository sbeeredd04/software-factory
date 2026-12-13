"""Bills for an order: one line per item, discounts, the deposit."""

from dataclasses import dataclass, field

from bakebook.menu import get_item

BULK_MIN_QTY = 12
BULK_PCT = 10
DEPOSIT_PCT = 20
DEPOSIT_OVER_CENTS = 3000


@dataclass
class Line:
    label: str
    cents: int


@dataclass
class Bill:
    lines: list = field(default_factory=list)

    @property
    def total_cents(self) -> int:
        return sum(line.cents for line in self.lines)

    @property
    def deposit_cents(self) -> int:
        return deposit_cents(self.total_cents)

    @property
    def balance_cents(self) -> int:
        """What is left to pay at pickup."""
        return self.total_cents - self.deposit_cents


def percent_of(cents: int, pct: int) -> int:
    """pct percent of cents, rounded half up to a whole cent."""
    return (cents * pct + 50) // 100


def deposit_cents(total_cents: int) -> int:
    """Deposit taken when an order is placed."""
    if total_cents > DEPOSIT_OVER_CENTS:
        return percent_of(total_cents, DEPOSIT_PCT)
    return 0


def price(items: dict[str, int]) -> Bill:
    """Bill for {code: quantity}, items in the order given."""
    if not items:
        raise ValueError("an order needs at least one item")
    bill = Bill()
    for code, qty in items.items():
        if qty <= 0:
            raise ValueError(f"quantity must be positive: {code}={qty}")
        item = get_item(code)
        subtotal = qty * item.price_cents
        bill.lines.append(Line(f"{qty} x {item.name}", subtotal))
        if qty >= BULK_MIN_QTY:
            bill.lines.append(Line(f"bulk {BULK_PCT}% off {item.name}",
                                   -percent_of(subtotal, BULK_PCT)))
    return bill
