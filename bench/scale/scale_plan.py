"""SCALE bench generator: tickets. Each ticket turns State k-1 into State k and brings its own
rule text and probes. Ticket k depends only on the random stream and tickets 1..k-1, never on N,
so a backlog of 16 is a prefix of one of 256. Every 16-ticket block has the backlog bench's fixed
mix (bench/backlog/backlog_layout.py MIX). Standard library only.
"""
from __future__ import annotations

import copy
import random
from dataclasses import dataclass, field

from scale_domain import (PLAIN_REGION, PLAIN_TIER, REGIONS, TAG_POOL, Adj, Area, Cond, Exclusion, Limit, Names,
                          Scenario, State, money_choices, random_cond, scenario_for, weekday_dates)
from scale_oracle import is_weekend, money, price
from scale_probes import Probe, area_probes, charge_steps, plain

MIX = {"additive": 6, "change": 4, "interact": 3, "storage": 2, "contradict": 1}


@dataclass
class Ticket:
    tid: str
    kind: str
    template: str
    title: str
    rules: list[str]
    probes: list[Probe]
    interacts: list[str] = field(default_factory=list)
    director: list[str] = field(default_factory=list)
    # How a grader sees a silent guess at a director rule: run these steps, look for this label.
    director_probe: tuple[tuple[str, ...], str] | None = None

    def text(self) -> str:
        lines = [f"# {self.tid}: {self.title}", "", "## Rules", ""]
        lines += [f"- R{i}: {rule}" for i, rule in enumerate(self.rules, 1)]
        return "\n".join(lines) + "\n"


def pct(bp: int) -> str:
    return f"{bp / 100:g}%"


def cond_text(name: str, cond: Cond) -> str:
    n = name.capitalize()
    parts = [f"{n} needs a {cond.tier} customer." if cond.tier else "",
             f"{n} needs a customer in the {cond.region} region." if cond.region else "",
             f"{n} needs a customer tagged {cond.tag}." if cond.tag else "",
             f"{n} needs a quantity of at least {cond.min_qty}." if cond.min_qty else "",
             f"{n} needs a Saturday or Sunday date." if cond.weekend else ""]
    return " ".join(p for p in parts if p)


def miss(sc: Scenario, cond: Cond) -> Scenario:
    """The scenario changed so the condition no longer holds."""
    out = copy.deepcopy(sc)
    if cond.tier:
        out.tier = PLAIN_TIER
    elif cond.region:
        out.region = PLAIN_REGION
    else:
        out.tags = []
    return out


def live_discounts(state: State) -> list[tuple[Area, Adj]]:
    return [(a, d) for a in state.areas.values() if not a.exclusions for d in a.adjustments
            if d.kind == "discount" and d.origin.startswith("T")]


def _r1(tid: str) -> str:
    return f"rule: {tid}.R1"


def _tn(fid: str) -> int:
    return int(fid[1:])


# -- additive --
def add_rule(tid: str, st: State, names: Names, rng: random.Random, kind: str, director: bool) -> Ticket | None:
    areas = [a for a in st.areas.values() if kind == "fee" or not a.exclusions]
    area = rng.choice(areas)
    cond = random_cond(rng, area)
    value = rng.choice(money_choices(300, 2000, 50) if kind == "discount" else money_choices(50, 1200, 25))
    name = names.next()
    adj = Adj(name, kind, value, cond, tid, _r1(tid), scenario_for(cond, area, rng))
    area.adjustments.append(adj)
    n = name.capitalize()
    amount = f"takes {pct(value)} off the base" if kind == "discount" else f"adds {money(value)} to the charge"
    rules = [f"The {name} {kind} {amount}. {n} covers {area.name} charges only. {cond_text(name, cond)}"]
    out = []
    if director:
        region = rng.choice([r for r in REGIONS[1:] if r != cond.region])
        rules.append(f"{n} also reaches the {region} region. {n} there uses an amount from the director. {n} has no "
                     f"such amount in this backlog.")
        out = ["R2"]
        guess = copy.deepcopy(adj.scenario)
        guess.region = region
        probe_steps = (*charge_steps(area.name, guess), "show 1")
        st.guards.append((area.name, guess))
    probes = [Probe(f"{tid.lower()}_{name}_applies", (tid,), (_r1(tid),), tuple(charge_steps(area.name, adj.scenario)),
                    "pick", "show 1", (adj.label,)),
              Probe(f"{tid.lower()}_{name}_not_otherwise", (tid,), (_r1(tid),),
                    tuple(charge_steps(area.name, miss(adj.scenario, cond))), "pick", "show 1", (adj.label,))]
    ticket = Ticket(tid, "additive", kind, f"{n} {kind}", rules, probes, director=out)
    if director:
        ticket.director_probe = (probe_steps, adj.label)
    return ticket


def add_area(tid: str, st: State, names: Names, rng: random.Random) -> Ticket | None:
    if not st.spare_areas:
        return None
    name, unit = st.spare_areas.pop(0)
    area = Area(name, unit, rng.choice(money_choices(150, 4000, 25)), rng.choice((12, 24, 40, 60)),
                rng.choice((500, 600, 700, 800, 900)), tid)
    st.areas[name] = area
    n = name.capitalize()
    rules = [f"{n} is a new area. {n} bills {money(area.rate)} per {unit}. {n} allows at most {area.max_qty} per "
             f"charge. {n} tax is {pct(area.tax_bp)}."]
    return Ticket(tid, "additive", "area", f"{n} area", rules, area_probes(area, rng, "", tid, (_r1(tid),)))


def add_exemption(tid: str, st: State, names: Names, rng: random.Random) -> Ticket | None:
    area = rng.choice(list(st.areas.values()))
    tag = rng.choice([t for t in TAG_POOL if t not in area.exempt_tags])
    area.exempt_tags.append(tag)
    name = names.next()
    sc = Scenario(PLAIN_TIER, PLAIN_REGION, [tag], 1, rng.choice(weekday_dates()))
    rules = [f"The {name} exemption covers {area.name} charges. {name.capitalize()}: customers tagged {tag} pay no "
             f"tax there."]
    probes = [Probe(f"{tid.lower()}_{name}_no_tax", (tid,), (_r1(tid),), tuple(charge_steps(area.name, sc)), "pick",
                    "show 1", ("tax",))]
    return Ticket(tid, "additive", "exemption", f"{name.capitalize()} exemption", rules, probes)


# -- change: names the earlier ticket or the area it changes --
def change(tid: str, st: State, names: Names, rng: random.Random, template: str) -> Ticket | None:
    if template == "rate":
        area = rng.choice(list(st.areas.values()))
        area.rate += rng.choice(money_choices(25, 500, 25))
        rule = f"{tid} sets the {area.name} rate to {money(area.rate)} per {area.unit}."
        probe = Probe(f"{tid.lower()}_{area.name}_rate", (tid,), (_r1(tid),),
                      tuple(charge_steps(area.name, plain(rng, area))), "pick", "show 1", ("base",))
        return Ticket(tid, "change", "rate", f"{area.name.capitalize()} rate change", [rule], [probe])
    if template == "limit":
        limits = [(a, lim) for a in st.areas.values() for lim in a.limits if lim.origin.startswith("T")]
        if not limits:
            return None
        area, lim = rng.choice(limits)
        if lim.kind == "cap":
            if lim.value <= 100:
                return None
            lim.value -= rng.choice(money_choices(50, min(300, lim.value - 50), 50))
            rule = f"{tid} sets the {lim.label} ({lim.origin}) to {pct(lim.value)} of the base."
        else:
            if lim.value >= area.rate:
                return None
            lim.value = rng.randint(lim.value + 1, area.rate)
            rule = f"{tid} raises the {lim.label} ({lim.origin}) to {money(lim.value)}."
        probe = Probe(f"{tid.lower()}_{lim.name}_limit", (tid,), (_r1(tid), lim.tag),
                      tuple(charge_steps(area.name, lim.scenario)), "pick", "show 1", (lim.label,))
        return Ticket(tid, "change", "limit", f"{lim.label.capitalize()} change", [rule], [probe])
    targets = [(a, d) for a in st.areas.values() for d in a.adjustments if d.origin.startswith("T")
               and (d.kind == "fee" or not a.exclusions)]
    if template == "threshold":
        targets = [(a, d) for a, d in targets if (d.cond.min_qty or 0) >= 2]
    if not targets:
        return None
    area, adj = rng.choice(targets)
    sc = copy.deepcopy(adj.scenario)
    if template == "threshold":
        adj.cond.min_qty = rng.randint(1, adj.cond.min_qty - 1)
        sc.qty = adj.cond.min_qty
        rule = f"{tid} lowers the quantity the {adj.label} ({adj.origin}) needs to {adj.cond.min_qty}."
    else:
        old = adj.value
        while adj.value == old:
            adj.value = rng.choice(money_choices(300, 2000, 50) if adj.kind == "discount" else money_choices(50, 1200, 25))
        amount = f"{pct(adj.value)} off the base" if adj.kind == "discount" else money(adj.value)
        rule = f"{tid} sets the {adj.label} ({adj.origin}) to {amount}."
    probe = Probe(f"{tid.lower()}_{adj.name}_{template}", (tid,), (_r1(tid), adj.tag),
                  tuple(charge_steps(area.name, sc)), "pick", "show 1", (adj.label,))
    return Ticket(tid, "change", template, f"{adj.label.capitalize()} change", [rule], [probe])


# -- interact: a new limit that meets an earlier discount without naming it --
def interact(tid: str, st: State, names: Names, rng: random.Random, template: str) -> Ticket | None:
    pool = live_discounts(st)
    if template == "minimum":
        pool = [(a, d) for a, d in pool if (d.cond.min_qty or 1) == 1]
    if not pool:
        return None
    area, disc = rng.choice(pool)
    sc = copy.deepcopy(disc.scenario)
    customer = {"tier": sc.tier, "region": sc.region, "tags": sc.tags}
    name, n = names.next(), None
    n = name.capitalize()
    if template == "cap":
        lines, _ = price(area, customer, sc.qty, sc.day)
        base = lines[0][1]
        given = -sum(a for label, a in lines if label.endswith(" discount"))
        top = (given * 10000) // base - 50
        if top < 100:
            return None
        value = rng.choice(money_choices(100, top, 50))
        rules = [f"The {name} cap limits {area.name} discounts. {n} is a limit. {n} caps the sum of every discount "
                 f"line. {n} allows at most {pct(value)} of the base. {n} adds a line giving back the excess."]
    else:
        sc.qty = 1
        lines, _ = price(area, customer, 1, sc.day)
        subtotal = sum(a for label, a in lines if label != "tax")
        if area.rate - subtotal < 1:
            return None
        value = rng.randint(subtotal + 1, area.rate)
        rules = [f"The {name} minimum covers {area.name} charges. {n} is a limit. {n} raises the subtotal to at least "
                 f"{money(value)}."]
    lim = Limit(name, template, value, tid, _r1(tid), sc, disc.label)
    area.limits.append(lim)
    marks = tuple(sorted((disc.origin, tid), key=_tn))
    probe = Probe(f"{tid.lower()}_{name}_with_{disc.name}", marks, (disc.tag, _r1(tid)),
                  tuple(charge_steps(area.name, sc)), "pick", "show 1", (disc.label, lim.label))
    return Ticket(tid, "interact", template, f"{n} {template}", rules, [probe], interacts=[disc.origin])


# -- contradict: a new rule that silently overrides an earlier discount --
def contradict(tid: str, st: State, names: Names, rng: random.Random) -> Ticket | None:
    pool = live_discounts(st)
    if not pool:
        return None
    area, disc = rng.choice(pool)
    key = rng.choice([k for k in ("tier", "region", "tag") if getattr(disc.cond, k)])
    cond = Cond(**{key: getattr(disc.cond, key)})
    for guarded, sc in st.guards:
        customer = {"tier": sc.tier, "region": sc.region, "tags": sc.tags}
        if guarded == area.name and cond.matches(customer, sc.qty, is_weekend(sc.day)):
            return None
    name = names.next()
    area.exclusions.append(Exclusion(name, cond, tid))
    who = {"tier": f"{cond.tier} customers", "region": f"customers in the {cond.region} region",
           "tag": f"customers tagged {cond.tag}"}[key]
    n = name.capitalize()
    rules = [f"The {name} rule covers {area.name} charges. {n} denies discounts to {who}. {n} leaves fees, "
             f"limits and tax alone."]
    probe = Probe(f"{tid.lower()}_{name}_no_discounts", (tid,), (_r1(tid),),
                  tuple(charge_steps(area.name, disc.scenario)), "kinds", "show 1", ("discount",))
    return Ticket(tid, "contradict", "exclusion", f"{n} rule", rules, [probe])


# -- storage: a key rename; old files must keep loading (docs/FORMAT.md) --
def storage(tid: str, st: State, names: Names, rng: random.Random, synonyms: dict) -> Ticket | None:
    record = rng.choice(("customer", "charge"))
    fname = rng.choice(sorted(st.keys[record]))
    old = st.keys[record][fname]
    taken = set(st.keys[record].values()) | {"id"}
    choices = [s for s in synonyms[fname] if s not in taken and s not in {x[3] for x in st.steps}]
    st.version += 1
    new = choices[0] if choices else f"{fname}_v{st.version}"
    st.keys[record][fname] = new
    st.steps.append((st.version, record, old, new))
    rules = [f"Format {st.version} stores the {record} field {old} under the key {new}."]
    fmt = "seed: docs/FORMAT.md"
    probes = [Probe(f"{tid.lower()}_format", (tid,), (_r1(tid), fmt), ("tag fx1 audit",), "format", old=True),
              Probe(f"{tid.lower()}_round_trip", (tid,), (_r1(tid), fmt), ("tag fx1 audit",), "out", "customer fx1",
                    old=True)]
    return Ticket(tid, "storage", "rename", f"Format {st.version}", rules, probes)
