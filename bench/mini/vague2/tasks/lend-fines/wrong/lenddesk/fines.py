"""Late fines. All money is in whole cents."""

from datetime import date

DAILY_FINE_CENTS = 30
GRACE_DAYS = 0
FINE_CAP_CENTS = 500


def half_up(cents: int) -> int:
    """Half of cents, rounded half up to a whole cent."""
    return (cents + 1) // 2


def days_late(due: date, returned: date) -> int:
    """Calendar days between the due date and the return, never negative."""
    return max(0, (returned - due).days)


def fine_cents(due: date, returned: date, member_kind: str = "adult") -> int:
    """Fine for one item. Staff pay nothing and children pay half."""
    if member_kind == "staff":
        return 0
    charged = days_late(due, returned) - GRACE_DAYS
    if charged <= 0:
        return 0
    cents = min(charged * DAILY_FINE_CENTS, FINE_CAP_CENTS)
    if member_kind == "child":
        cents = half_up(cents)
    return cents


def money(cents: int) -> str:
    """Cents as a decimal string, for example 125 -> '1.25'."""
    whole, part = divmod(cents, 100)
    return f"{whole}.{part:02d}"
