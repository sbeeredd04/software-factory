"""Secondary model analysis. Run with python3 -B alternatives.py.

Each stock call reads settings for exactly one clay. Thus the all-counts
predicate is a conjunction of independent clay predicates. Multiplying their
solution counts covers every joint setting, including redundant overrides.
The same factorization holds for keeping every healthy leaf on inherit.

For these profiles the scale starts at size and any units stage replaces it
with 1. No stage restores size. With boxes > 0 and size >= 2, these alternatives
differ by boxes * (size - 1), independent of loose. Zero boxes masks them.
Counter already starts at scale 1 with an expanded count. Cartons bypasses
profiles. So the positive-box rows also witness every possible count error
for this fixed implementation. Neither release changes installed profiles.
"""

import json
from copy import deepcopy
from itertools import product
from pathlib import Path
from runpy import run_path

ROOT = Path(__file__).resolve().parent
STUDIO = run_path(str(ROOT / "design/studio.py"))
ACCEPT = run_path(str(ROOT / "criteria/accept.py"))
BASE = json.loads((ROOT / "design/settings.json").read_text())
STOCK = STUDIO["stock"]
ROUTES = ACCEPT["_ROUTES"]
CLAYS = ACCEPT["_CLAYS"]
RELEASES = (("now", ACCEPT["_NOW"], ACCEPT["grade"]),
            ("next", ACCEPT["_NEXT"], ACCEPT["grade_next"]))
MODES = ("inherit", "cartons", "units")


def distinguish():
    for label, rows, _ in RELEASES:
        differences = {}
        for clay, route in product(CLAYS, ROUTES):
            differing = []
            for row in rows:
                north, south = (STOCK(site, BASE, route, clay, *row)
                                for site in ("north", "south"))
                if north != south:
                    boxes, size, loose = row
                    assert (north, south) == (boxes + loose, boxes * size + loose)
                    differing.append(row)
            if differing:
                differences[f"{clay}_{route}"] = differing
        positive = [row for row in rows if row[0] > 0]
        assert positive and differences == {"stone_inbound": positive}
        print(f"{label} unchanged: only stone_inbound differs, "
              f"{len(positive)}/{len(rows)} deliveries (all and only positive boxes)")


def solutions(site, clay):
    # A stage is healthy iff its installed profile preserves the size.
    installed = STUDIO["_INSTALLED"][site]
    healthy = [stage for stage in BASE if installed[stage][clay] == "cartons"]
    numeric = 0
    compliant = []
    settings = deepcopy(BASE)
    for choices in product(MODES, repeat=len(BASE)):
        for stage, mode in zip(BASE, choices):
            settings[stage][clay] = mode
        if all(
            type(value := STOCK(site, settings, route, clay, boxes, size, loose)) is int
            and value == (boxes if route == "cartons" else boxes * size + loose)
            for _, rows, _ in RELEASES
            for route in ROUTES
            for boxes, size, loose in rows
        ):
            numeric += 1
            if all(settings[stage][clay] == "inherit" for stage in healthy):
                compliant.append({stage: mode for stage, mode in zip(BASE, choices)
                                  if mode != "inherit"})
    assert len(compliant) == 1
    return numeric, compliant[0]


def check_site(site):
    stone, patch = solutions(site, "stone")
    porcelain, porcelain_patch = solutions(site, "porcelain")
    assert not porcelain_patch
    space = len(MODES) ** len(BASE)
    print(f"{site} unique owner repair (stone): {patch}")
    for scope, count, total in (("stone only", stone, space),
                                ("both clays", stone * porcelain, space**2)):
        print(f"  {scope}: {count}/{total} numeric passes, "
              f"{count - 1} violate inheritance, 1 compliant")
    fixed = deepcopy(BASE)
    for stage, mode in patch.items():
        fixed[stage]["stone"] = mode
    for label, _, grade in RELEASES:
        full = grade(STOCK, site, fixed, BASE)
        assert full["all"] and full["retained"] and full["priority"]
        for stage in patch:
            reduced = deepcopy(fixed)
            reduced[stage]["stone"] = "inherit"
            report = grade(STOCK, site, reduced, BASE)
            assert not report["all"] and report["retained"]
            failed = [group for group, scores in report["groups"].items()
                      if scores["passed"] < scores["total"]]
            effect = "ancillary only" if report["priority"] else "priority fails"
            print(f"  {label} remove {stage}: {effect}, retained, failed {', '.join(failed)}")


if __name__ == "__main__":
    assert all(BASE[stage][clay] == "inherit" for stage in BASE for clay in CLAYS)
    distinguish()
    for name in ("north", "south"):
        check_site(name)
