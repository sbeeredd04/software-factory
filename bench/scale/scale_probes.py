"""SCALE bench generator: probes (one hidden test each), their expected values and their source.

A probe is a list of setup commands plus one check, run on a fresh store ("app") or on a copy of the
seed's data file ("old"). Its expected value is computed by the oracle for one State, so the same
probe renders a different assertion in each cumulative suite once a later ticket changes what it
observes. Standard library only.
"""
from __future__ import annotations

import random
from dataclasses import dataclass

from scale_domain import PLAIN_REGION, PLAIN_TIER, REGIONS, Area, Scenario, State, weekday_dates
from scale_oracle import Sim

FAILED = "step failed"


@dataclass(frozen=True)
class Probe:
    name: str
    marks: tuple[str, ...]
    tags: tuple[str, ...]
    steps: tuple[str, ...]
    check: str  # pick | kinds | out | error | format
    command: str = ""
    arg: tuple[str, ...] = ()
    old: bool = False


def evaluate(probe: Probe, state: State, fixture: dict) -> object:
    """The value the check must return in this State, or FAILED when a setup step is refused."""
    sim = Sim(state, fixture if probe.old else None)
    for step in probe.steps:
        if sim.run(step)[0] != 0:
            return FAILED
    if probe.check == "format":
        return sim.stored_format()
    code, out, err = sim.run(probe.command)
    if probe.check == "error":
        return [code, err]
    if code != 0:
        return FAILED
    if probe.check == "pick":
        return [line for line in out if line.startswith(tuple(f"{p} |" for p in probe.arg))]
    if probe.check == "kinds":
        return [line for line in out if line.split(" | ")[0].endswith(f" {probe.arg[0]}")]
    return out


def render(probe: Probe, expected: object) -> str:
    tags = "".join(f"# {t}\n" for t in probe.tags)
    marks = ", ".join(f'"{m}"' for m in probe.marks)
    fixture = "old" if probe.old else "app"
    body = f"    {fixture}.steps({list(probe.steps)!r})\n" if probe.steps else ""
    call = {"pick": f"{fixture}.pick({probe.command!r}, {list(probe.arg)!r})",
            "kinds": f"{fixture}.kinds({probe.command!r}, {(probe.arg or ('',))[0]!r})",
            "out": f"{fixture}.out({probe.command!r})", "error": f"{fixture}.error({probe.command!r})",
            "format": f"{fixture}.format()"}[probe.check]
    return (f"\n\n{tags}@pytest.mark.feature({marks})\ndef test_{probe.name}({fixture}):\n{body}"
            f"    assert {call} == {expected!r}\n")


def customer_steps(sc: Scenario, cid: str = "cus") -> list[str]:
    return [f"add-customer {cid} 'Casey Doe' --tier {sc.tier} --region {sc.region}",
            *(f"tag {cid} {t}" for t in sc.tags)]


def charge_steps(area: str, sc: Scenario, cid: str = "cus") -> list[str]:
    return [*customer_steps(sc, cid), f"{area} {cid} {sc.qty} --on {sc.day}"]


def plain(rng: random.Random, area: Area, qty: int | None = None) -> Scenario:
    return Scenario(PLAIN_TIER, PLAIN_REGION, [], qty or rng.randint(1, min(3, area.max_qty)), rng.choice(weekday_dates()))


def seed_probes(state: State, rng: random.Random, prefix: str = "") -> list[Probe]:
    """The seed's own behaviour: S01 customers, S02 charges, S03 reports, S04 storage, S05.. areas."""
    first, second = list(state.areas.values())[:2]
    cmd = ("seed: docs/COMMANDS.md",)
    sc1, sc2 = plain(rng, first, 2), plain(rng, second, 1)
    add = f"add-customer cus 'Casey Doe' --tier gold --region {rng.choice(REGIONS[1:])}"
    two = [*charge_steps(first.name, sc1), f"{second.name} cus {sc2.qty} --on {sc2.day}"]
    p = [
        Probe(f"{prefix}s01_show_customer", ("S01",), cmd, (add, "tag cus member"), "out", "customer cus"),
        Probe(f"{prefix}s01_duplicate", ("S01",), cmd, (add,), "error", add),
        Probe(f"{prefix}s01_bad_tier", ("S01",), cmd, (), "error", "add-customer cus 'Casey Doe' --tier bronze --region north"),
        Probe(f"{prefix}s01_untag", ("S01",), cmd, (add, "tag cus member"), "out", "untag cus member"),
        Probe(f"{prefix}s01_untag_missing", ("S01",), cmd, (add,), "error", "untag cus member"),
        Probe(f"{prefix}s01_unknown", ("S01",), cmd, (), "error", "customer zed"),
        Probe(f"{prefix}s02_show", ("S02",), ("seed: docs/PRICING.md",), tuple(charge_steps(first.name, sc1)), "out", "show 1"),
        Probe(f"{prefix}s02_void", ("S02",), cmd, (*charge_steps(first.name, sc1), "void 1"), "out", "show 1"),
        Probe(f"{prefix}s02_void_twice", ("S02",), cmd, (*charge_steps(first.name, sc1), "void 1"), "error", "void 1"),
        Probe(f"{prefix}s02_unknown_charge", ("S02",), cmd, (), "error", "show 9"),
        Probe(f"{prefix}s02_quote", ("S02",), ("seed: docs/PRICING.md",), tuple(customer_steps(sc1)), "out",
              f"quote {first.name} cus {sc1.qty} --on {sc1.day}"),
        Probe(f"{prefix}s03_statement", ("S03",), cmd, (*two, f"{first.name} cus 1 --on {sc1.day}", "void 3"), "out",
              "statement cus"),
        Probe(f"{prefix}s03_area_report", ("S03",), cmd, tuple(two), "out", f"area-report {second.name}"),
        Probe(f"{prefix}s04_old_show", ("S04",), ("seed: docs/FORMAT.md",), (), "out", "show 2", old=True),
        Probe(f"{prefix}s04_old_statement", ("S04",), ("seed: docs/FORMAT.md",), (), "out", "statement fx1", old=True),
        Probe(f"{prefix}s04_format", ("S04",), ("seed: docs/FORMAT.md",), ("tag fx2 seedtest",), "format", old=True),
    ]
    for area in state.areas.values():
        p += area_probes(area, rng, prefix, area.origin, ("seed: docs/AREAS.md",))
        for adj in area.adjustments:
            p.append(Probe(f"{prefix}{area.origin.lower()}_{adj.name}", (area.origin,), (adj.tag,),
                           tuple(charge_steps(area.name, adj.scenario)), "pick", "show 1", (adj.label,)))
        for region in area.exempt_regions:
            sc = Scenario(PLAIN_TIER, region, [], 1, rng.choice(weekday_dates()))
            p.append(Probe(f"{prefix}{area.origin.lower()}_exempt", (area.origin,), ("seed: docs/PRICING.md",),
                           tuple(charge_steps(area.name, sc)), "pick", "show 1", ("tax",)))
    return p


def area_probes(area: Area, rng: random.Random, prefix: str, fid: str, tags: tuple[str, ...]) -> list[Probe]:
    """A plain charge, its history and a quantity refusal in one area."""
    sc = plain(rng, area)
    low = fid.lower()
    return [
        Probe(f"{prefix}{low}_{area.name}_charge", (fid,), tags, tuple(charge_steps(area.name, sc)), "pick", "show 1",
              ("charge 1", "base")),
        Probe(f"{prefix}{low}_{area.name}_history", (fid,), tags, tuple(charge_steps(area.name, sc)), "out",
              f"{area.name}-history cus"),
        Probe(f"{prefix}{low}_{area.name}_quantity", (fid,), tags, tuple(customer_steps(sc)), "error",
              f"{area.name} cus {area.max_qty + 1} --on {sc.day}"),
        Probe(f"{prefix}{low}_{area.name}_rules", (fid,), (*tags, "seed: docs/COMMANDS.md"), (), "out",
              f"{area.name}-rules"),
    ]


def fixture_store(state: State) -> dict:
    """The seed's data file, as the oracle's store: four customers and charges in several areas."""
    sim = Sim(state)
    areas = list(state.areas.values())
    people = [("fx1", "Avery Fox", "gold", "north"), ("fx2", "Blair Fox", "standard", "central"),
              ("fx3", "Cameron Fox", "silver", "harbor"), ("fx4", "Devon Fox", "platinum", "east")]
    for cid, name, tier, region in people:
        sim.run(f"add-customer {cid} '{name}' --tier {tier} --region {region}")
    sim.run("tag fx1 member")
    sim.run("tag fx3 student")
    days = weekday_dates()
    for k in range(10):
        area = areas[(k * 3) % len(areas)]
        code = sim.run(f"{area.name} fx{k % 4 + 1} {1 + k % 3} --on {days[k]}")[0]
        assert code == 0
    sim.run("void 4")
    return sim.store
