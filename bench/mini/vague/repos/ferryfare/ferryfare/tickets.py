"""Printable tickets."""

from ferryfare.fares import Quote
from ferryfare.routes import PORTS

WIDTH = 36


def money(cents: int) -> str:
    """Cents as a decimal string, for example 1250 -> '12.50'."""
    sign = "-" if cents < 0 else ""
    whole, part = divmod(abs(cents), 100)
    return f"{sign}{whole}.{part:02d}"


def ticket_code(q: Quote) -> str:
    """Short code printed on the ticket, for example HAV-TAR-3P-R."""
    code = f"{q.origin}-{q.dest}-{len(q.passengers)}P"
    return code + ("-R" if q.return_trip else "")


def _row(label: str, cents: int) -> str:
    amount = money(cents)
    return "  " + label + " " * max(1, WIDTH - len(label) - len(amount)) + amount


def format_ticket(q: Quote) -> str:
    """The ticket as printed: route, one row per quote line, and the total."""
    zone_word = "zone" if q.zones == 1 else "zones"
    rows = [
        "Marrow Isles Ferry",
        f"{q.origin} {PORTS[q.origin]} -> {q.dest} {PORTS[q.dest]} ({q.zones} {zone_word})",
    ]
    rows.extend(_row(line.label, line.cents) for line in q.lines)
    rows.append(_row("total", q.total_cents))
    rows.append(f"code {ticket_code(q)}")
    return "\n".join(rows)
