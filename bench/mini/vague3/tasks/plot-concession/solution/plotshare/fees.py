"""The yearly plot bill."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date

from plotshare.model import Member, Plot
from plotshare.money import money, percent_of

RATE_PER_M2 = 85  # cents per square metre per season
RAISED_BED = 1500
WATER = 2400
CONCESSION_PERCENT = 30  # from the 2026 season on (1.3.0)
OLD_CONCESSION_PERCENT = 50  # seasons before 2026 keep the rate they were billed at
NEW_CONCESSION_SEASON = 2026
DUE_MONTH = 3
DUE_DAY = 1
FIRST_SEASON = 2020
LAST_SEASON = 2100


@dataclass(frozen=True)
class Line:
    label: str
    cents: int


@dataclass
class Bill:
    member: int
    plot: str
    season: int
    lines: list[Line] = field(default_factory=list)
    paid_on: date | None = None

    @property
    def total_cents(self) -> int:
        return sum(line.cents for line in self.lines)

    @property
    def due(self) -> date:
        return due_date(self.season)


def due_date(season: int) -> date:
    """Every bill is due on 1 March of its season."""
    return date(season, DUE_MONTH, DUE_DAY)


def concession_percent(season: int) -> int:
    """The concession rate for a season: 30 percent from 2026, 50 percent before."""
    return CONCESSION_PERCENT if season >= NEW_CONCESSION_SEASON else OLD_CONCESSION_PERCENT


def check_season(season: int) -> None:
    if not FIRST_SEASON <= season <= LAST_SEASON:
        raise ValueError(f"season {season} is out of range")


def annual_bill(plot: Plot, member: Member, season: int, paid_on: date | None = None) -> Bill:
    """The bill for one member's plot for one season, lines in README order."""
    check_season(season)
    if member.plot != plot.code:
        raise ValueError(f"member {member.number} does not hold plot {plot.code}")
    lines = [Line(f"Rent {plot.area_m2} m2", plot.area_m2 * RATE_PER_M2)]
    if plot.raised:
        lines.append(Line("Raised bed", RAISED_BED))
    if plot.tap:
        lines.append(Line("Water", WATER))
    if member.concession:
        subtotal = sum(line.cents for line in lines)
        percent = concession_percent(season)
        lines.append(Line(f"Concession {percent}%", -percent_of(subtotal, percent)))
    return Bill(member.number, plot.code, season, lines, paid_on)


def render(bill: Bill, name: str) -> str:
    """The bill as printed by the bill command."""
    out = [f"Plot bill, season {bill.season}, member {bill.member} ({name}), plot {bill.plot}"]
    for line in bill.lines:
        out.append(f"  {line.label:<24}{money(line.cents):>10}")
    out.append(f"  {'Total':<24}{money(bill.total_cents):>10}")
    out.append(f"Due {bill.due:%d/%m/%Y}")
    if bill.paid_on is not None:
        out.append(f"Paid {bill.paid_on:%d/%m/%Y}")
    return "\n".join(out)
