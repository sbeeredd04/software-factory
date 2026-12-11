"""Fare rules. All money is in whole cents."""

from dataclasses import dataclass

from ferryfare.routes import check_port, zones_between

BOARDING_CENTS = 200
ZONE_CENTS = 350
CHILD_PCT = 50
SENIOR_PCT = 30
CARD_PCT = 10
RETURN_PCT = 80
INFANT_AGE = 2
CHILD_AGE = 12
SENIOR_AGE = 60
MAX_PARTY = 12
GROUP_MIN = 6
GROUP_PCT = 15
KINDS = ("adult", "child", "senior", "infant")


@dataclass
class Line:
    label: str
    cents: int


@dataclass
class Quote:
    origin: str
    dest: str
    zones: int
    passengers: tuple
    return_trip: bool = False
    lines: list | None = None

    def __post_init__(self):
        if self.lines is None:
            self.lines = []

    @property
    def total_cents(self) -> int:
        return sum(line.cents for line in self.lines)


def percent_of(cents: int, pct: int) -> int:
    """pct percent of cents, rounded half up to a whole cent."""
    return (cents * pct + 50) // 100


def passenger_kind(age: int) -> str:
    """Fare kind for a passenger of the given age in whole years."""
    if age < 0:
        raise ValueError("age cannot be negative")
    if age < INFANT_AGE:
        return "infant"
    if age < CHILD_AGE:
        return "child"
    if age >= SENIOR_AGE:
        return "senior"
    return "adult"


def single_fare(kind: str, zones: int) -> int:
    """One-way fare in cents for one passenger of a kind."""
    if kind not in KINDS:
        raise ValueError(f"unknown passenger kind: {kind!r}")
    base = BOARDING_CENTS + ZONE_CENTS * zones
    if kind == "infant":
        return 0
    if kind == "child":
        return base - percent_of(base, CHILD_PCT)
    if kind == "senior":
        return base - percent_of(base, SENIOR_PCT)
    return base


def _passenger_label(kind: str, count: int) -> str:
    if kind == "child":
        return f"{count} x child ({CHILD_PCT}% off)"
    if kind == "senior":
        return f"{count} x senior ({SENIOR_PCT}% off)"
    return f"{count} x {kind}"


def _check_party(passengers) -> tuple:
    party = tuple(passengers)
    if not party:
        raise ValueError("a quote needs at least one passenger")
    if len(party) > MAX_PARTY:
        raise ValueError(f"party too large: {len(party)} (max {MAX_PARTY})")
    for kind in party:
        if kind not in KINDS:
            raise ValueError(f"unknown passenger kind: {kind!r}")
    return party


def _discount_options(running: int, party: tuple, card: bool) -> list:
    """Every discount the party could get, as (label, cents) pairs."""
    options = []
    if card:
        options.append(("islander card", percent_of(running, CARD_PCT)))
    counted = sum(1 for kind in party if kind != "infant")
    if counted >= GROUP_MIN:
        options.append(("group discount", percent_of(running, GROUP_PCT)))
    return options


def quote(origin: str, dest: str, passengers, *, return_trip: bool = False,
          card: bool = False) -> Quote:
    """Price a trip for a party. passengers is a list of kinds from KINDS."""
    a, b = check_port(origin), check_port(dest)
    zones = zones_between(a, b)
    party = _check_party(passengers)
    result = Quote(a, b, zones, party, return_trip)
    for kind in KINDS:
        count = party.count(kind)
        if count:
            result.lines.append(Line(_passenger_label(kind, count),
                                     count * single_fare(kind, zones)))
    if return_trip:
        result.lines.append(Line("return trip", percent_of(result.total_cents, RETURN_PCT)))
    options = _discount_options(result.total_cents, party, card)
    if options:
        label, cents = max(options, key=lambda option: option[1])
        result.lines.append(Line(label, -cents))
    return result
