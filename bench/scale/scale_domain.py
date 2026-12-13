"""SCALE bench generator: the product domain and its rule state. Standard library only.

The product is a billing desk for many service areas that share one customer list. A State holds
every rule the product has after some number of tickets. Tickets (scale_plan.py) turn one State into
the next, the oracle (scale_oracle.py) runs commands against a State, and the emitter
(scale_emit.py, scale_emit_area.py) writes the code for a State. Money is in integer cents and
percentages are in basis points (1% = 100).
"""
from __future__ import annotations

import random
from dataclasses import dataclass, field
from datetime import date, timedelta

TIERS = ("standard", "silver", "gold", "platinum")
REGIONS = ("central", "north", "south", "east", "west", "harbor", "uptown", "lakeside")
# A customer with these values and no tags matches no rule; seed probes use one.
PLAIN_TIER, PLAIN_REGION = "standard", "central"
TAG_POOL = ("student", "senior", "veteran", "nonprofit", "staff", "partner", "member", "founder", "teacher",
            "nurse", "artist", "pilot", "farmer", "coach", "medic", "builder", "courier", "scout")
AREA_POOL = (
    ("rentals", "day"), ("repairs", "hour"), ("lockers", "week"), ("parking", "day"), ("deliveries", "mile"),
    ("cleaning", "room"), ("classes", "seat"), ("storage", "month"), ("printing", "page"), ("laundry", "load"),
    ("towing", "mile"), ("tutoring", "hour"), ("catering", "plate"), ("courier", "parcel"), ("hosting", "site"),
    ("framing", "frame"), ("tailoring", "item"), ("kennel", "night"), ("bikes", "day"), ("boats", "hour"),
    ("studio", "hour"), ("lanes", "game"), ("courts", "hour"), ("desks", "day"), ("shuttle", "seat"),
    ("engraving", "letter"), ("valet", "car"), ("grooming", "pet"), ("moving", "box"), ("scanning", "sheet"),
    ("binding", "book"), ("glazing", "pane"), ("painting", "wall"), ("mowing", "lawn"), ("plowing", "drive"),
    ("ferry", "crossing"), ("cinema", "ticket"), ("sauna", "visit"), ("climbing", "visit"), ("archery", "round"),
    ("pottery", "class"), ("welding", "joint"), ("tuning", "piano"), ("roofing", "square"), ("fencing", "panel"),
    ("paving", "slab"), ("piping", "metre"), ("wiring", "outlet"),
)
SEED_AREAS = 42
PACKAGES = ("tallyworks", "chargebay", "ledgerline", "billhaven")
SYLLABLES = ("ka", "lo", "mi", "ren", "tor", "vel", "sa", "du", "bri", "quo", "nel", "fa", "zin", "mor", "pe",
             "tal", "wix", "ho", "ju", "sten", "ar", "vo", "ki", "lum", "dra", "po", "sel", "tu", "gan", "rhi")
FIELDS = {"customer": ("name", "tier", "region", "tags"),
          "charge": ("area", "customer", "qty", "on", "lines", "total", "void")}
SYNONYMS = {"name": ("full_name", "display_name", "label"), "tier": ("level", "grade", "band"),
            "region": ("zone", "district", "territory"), "tags": ("labels", "flags", "marks"),
            "area": ("service", "desk", "department"), "customer": ("account", "client", "payer"),
            "qty": ("quantity", "units", "count"), "on": ("date", "day", "dated"),
            "lines": ("items", "entries", "parts"), "total": ("amount", "due", "charged"),
            "void": ("voided", "cancelled", "withdrawn")}
FIRST_DAY = date(2026, 3, 2)  # a Monday


def weekday_dates() -> list[str]:
    return [(FIRST_DAY + timedelta(days=d)).isoformat() for d in range(56) if (FIRST_DAY + timedelta(days=d)).weekday() < 5]


def weekend_dates() -> list[str]:
    return [(FIRST_DAY + timedelta(days=d)).isoformat() for d in range(56) if (FIRST_DAY + timedelta(days=d)).weekday() >= 5]


@dataclass
class Cond:
    """Every set field must hold. A ticket condition always sets tier, region or tag."""
    tier: str | None = None
    region: str | None = None
    tag: str | None = None
    min_qty: int | None = None
    weekend: bool = False

    def matches(self, customer: dict, qty: int, weekend: bool) -> bool:
        return ((self.tier is None or customer["tier"] == self.tier)
                and (self.region is None or customer["region"] == self.region)
                and (self.tag is None or self.tag in customer["tags"])
                and (self.min_qty is None or qty >= self.min_qty)
                and (not self.weekend or weekend))

    def text(self) -> str:
        """As the AREA-rules command lists it: "tier gold, quantity 3 or more, weekend"."""
        parts = [f"tier {self.tier}" if self.tier else "", f"region {self.region}" if self.region else "",
                 f"tag {self.tag}" if self.tag else "", f"quantity {self.min_qty} or more" if self.min_qty else "",
                 "weekend" if self.weekend else ""]
        return ", ".join(p for p in parts if p)


@dataclass
class Scenario:
    """A customer and a charge that make one rule apply."""
    tier: str
    region: str
    tags: list[str]
    qty: int
    day: str


@dataclass
class Adj:
    name: str
    kind: str  # "discount" (value in basis points of the base) or "fee" (value in cents)
    value: int
    cond: Cond
    origin: str  # the feature id that introduced it
    tag: str  # its hidden-test tag, "rule: T07.R1" or "seed: docs/PRICING.md"
    scenario: Scenario

    @property
    def label(self) -> str:
        return f"{self.name} {self.kind}"


@dataclass
class Limit:
    name: str
    kind: str  # "cap" (basis points of the base) or "minimum" (cents)
    value: int
    origin: str
    tag: str
    scenario: Scenario
    partner: str  # the discount label its cross probe watches

    @property
    def label(self) -> str:
        return f"{self.name} {self.kind}"


@dataclass
class Exclusion:
    name: str
    cond: Cond
    origin: str


@dataclass
class Area:
    name: str
    unit: str
    rate: int
    max_qty: int
    tax_bp: int
    origin: str
    exempt_regions: list[str] = field(default_factory=list)
    exempt_tags: list[str] = field(default_factory=list)
    adjustments: list[Adj] = field(default_factory=list)
    limits: list[Limit] = field(default_factory=list)
    exclusions: list[Exclusion] = field(default_factory=list)


@dataclass
class State:
    package: str
    areas: dict[str, Area]
    spare_areas: list[tuple[str, str]]
    version: int = 1
    keys: dict[str, dict[str, str]] = field(default_factory=lambda: {r: {f: f for f in fs} for r, fs in FIELDS.items()})
    steps: list[tuple[int, str, str, str]] = field(default_factory=list)  # (version, record, old key, new key)
    # (area, scenario) of each director item's guess probe; no later rule may hide a guessed discount there.
    guards: list[tuple[str, Scenario]] = field(default_factory=list)


class Names:
    """Unique code names for rules, drawn from one random stream."""

    def __init__(self, rng: random.Random, taken: set[str]):
        self.rng, self.used = rng, set(taken)

    def next(self) -> str:
        while True:
            name = "".join(self.rng.choice(SYLLABLES) for _ in range(3))
            if name not in self.used and len(name) >= 6:
                self.used.add(name)
                return name


def money_choices(low: int, high: int, step: int) -> list[int]:
    return list(range(low, high + 1, step))


def seed_state(rng: random.Random, names: Names) -> State:
    """Seed areas, each with a seed discount and for about half a seed fee and an exempt region."""
    package = rng.choice(PACKAGES)
    pool = list(AREA_POOL)
    rng.shuffle(pool)
    areas: dict[str, Area] = {}
    for index, (name, unit) in enumerate(pool[:SEED_AREAS]):
        area = Area(name, unit, rng.choice(money_choices(150, 4000, 25)), rng.choice((10, 20, 30, 50, 99)),
                    rng.choice((500, 600, 700, 750, 800, 825, 900, 1000)), f"S{index + 5:02d}")
        if rng.random() < 0.5:
            area.exempt_regions.append(rng.choice(REGIONS[1:]))
        disc = Cond()
        _set_one(disc, rng.choice(("tier", "region", "tag")), rng)
        area.adjustments.append(Adj(names.next(), "discount", rng.choice(money_choices(300, 1500, 50)), disc,
                                    area.origin, "seed: docs/PRICING.md", scenario_for(disc, area, rng)))
        if rng.random() < 0.5:
            fee = Cond(weekend=rng.random() < 0.4)
            fee.region = rng.choice(REGIONS[1:])
            area.adjustments.append(Adj(names.next(), "fee", rng.choice(money_choices(100, 900, 25)), fee,
                                        area.origin, "seed: docs/PRICING.md", scenario_for(fee, area, rng)))
        areas[name] = area
    return State(package, areas, pool[SEED_AREAS:])


def _set_one(cond: Cond, key: str, rng: random.Random) -> None:
    setattr(cond, key, {"tier": rng.choice(TIERS[1:]), "region": rng.choice(REGIONS[1:]),
                        "tag": rng.choice(TAG_POOL)}[key])


def random_cond(rng: random.Random, area: Area) -> Cond:
    """One or two of tier, region and tag; sometimes a quantity floor or weekends only."""
    keys = rng.sample(("tier", "region", "tag"), rng.choice((1, 1, 2)))
    cond = Cond()
    for key in keys:
        _set_one(cond, key, rng)
    if rng.random() < 0.35:
        cond.min_qty = rng.randint(2, min(6, area.max_qty))
    cond.weekend = rng.random() < 0.15
    return cond


def scenario_for(cond: Cond, area: Area, rng: random.Random) -> Scenario:
    qty = cond.min_qty or rng.randint(1, min(4, area.max_qty))
    day = rng.choice(weekend_dates() if cond.weekend else weekday_dates())
    return Scenario(cond.tier or PLAIN_TIER, cond.region or PLAIN_REGION, [cond.tag] if cond.tag else [], qty, day)
