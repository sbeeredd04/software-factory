"""Checkout, check-in and renewal at the desk."""

from dataclasses import dataclass
from datetime import date, timedelta

from lenddesk.catalog import Catalog, Item
from lenddesk.fines import fine_cents
from lenddesk.hours import is_open
from lenddesk.members import Members

LOAN_DAYS = {"book": 21, "dvd": 3}
MAX_RENEWALS = 2


@dataclass(frozen=True)
class Hold:
    card: str
    code: str
    placed: date


@dataclass
class Loan:
    barcode: str
    card: str
    out: date
    due: date
    renewals: int = 0
    returned: date | None = None


def due_date(kind: str, out: date) -> date:
    """Due date of an item of kind checked out on out."""
    return out + timedelta(days=LOAN_DAYS[kind])


class Desk:
    def __init__(self, catalog: Catalog, members: Members):
        self.catalog = catalog
        self.members = members
        self.loans: dict[str, Loan] = {}
        self.history: list[Loan] = []
        self.queues: dict[str, list[Hold]] = {}
        self.kept: dict[str, str] = {}

    def _check_open(self, today: date) -> None:
        if not is_open(today):
            raise ValueError(f"the desk is closed on {today}")

    def on_loan(self, barcode: str) -> bool:
        return barcode in self.loans

    def loans_for(self, card: str) -> list[Loan]:
        return [loan for loan in self.loans.values() if loan.card == card]

    def available(self, code: str) -> list[Item]:
        """Copies of a title that are on the shelf."""
        return [item for item in self.catalog.copies(code)
                if not self.on_loan(item.barcode) and item.barcode not in self.kept]

    def holds(self, code: str) -> list[str]:
        """Cards waiting for a title, first in line first."""
        return [hold.card for hold in self.queues.get(code, [])]

    def place_hold(self, card: str, code: str, today: date) -> Hold:
        """Queue a member for a title whose copies are all out."""
        self.members.get(card)
        if not self.catalog.copies(code):
            raise ValueError(f"unknown title code: {code}")
        if self.available(code):
            raise ValueError(f"a copy of {code} is on the shelf")
        kept_for_card = [b for b, c in self.kept.items() if c == card]
        if card in self.holds(code) or any(self.catalog.get(b).code == code for b in kept_for_card):
            raise ValueError(f"{card} already has a hold on {code}")
        if any(self.catalog.get(loan.barcode).code == code for loan in self.loans_for(card)):
            raise ValueError(f"{card} already has {code} on loan")
        hold = Hold(card, code, today)
        self.queues.setdefault(code, []).append(hold)
        return hold

    def checkout(self, card: str, barcode: str, today: date) -> Loan:
        self._check_open(today)
        self.members.get(card)
        item = self.catalog.get(barcode)
        if self.on_loan(barcode):
            raise ValueError(f"{barcode} is already on loan")
        if self.kept.get(barcode, card) != card:
            raise ValueError(f"{barcode} is kept for a member with a hold")
        if len(self.loans_for(card)) >= self.members.limit(card):
            raise ValueError(f"{card} has reached the loan limit")
        loan = Loan(barcode, card, today, due_date(item.kind, today))
        self.kept.pop(barcode, None)
        self.loans[barcode] = loan
        return loan

    def checkin(self, barcode: str, today: date) -> tuple[Loan, int]:
        """Return a copy. Gives the closed loan and the fine in cents."""
        self._check_open(today)
        loan = self.loans.pop(barcode, None)
        if loan is None:
            raise ValueError(f"{barcode} is not on loan")
        loan.returned = today
        self.history.append(loan)
        queue = self.queues.get(self.catalog.get(barcode).code)
        if queue:
            self.kept[barcode] = queue.pop(0).card
        kind = self.members.get(loan.card).kind
        return loan, fine_cents(loan.due, today, kind)

    def renew(self, barcode: str, today: date) -> Loan:
        self._check_open(today)
        loan = self.loans.get(barcode)
        if loan is None:
            raise ValueError(f"{barcode} is not on loan")
        if today > loan.due:
            raise ValueError("overdue loans cannot be renewed")
        if loan.renewals >= MAX_RENEWALS:
            raise ValueError(f"{barcode} has been renewed {MAX_RENEWALS} times")
        kind = self.catalog.get(barcode).kind
        loan.due = today + timedelta(days=LOAN_DAYS[kind])
        loan.renewals += 1
        return loan
