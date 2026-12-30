"""Exact decision trees for one fixed, unedited ferry configuration.

Only fresh, noiseless probe results constrain the site. A stale reading may
come from any site and must be omitted. The three sites are equally likely
and each probe costs one. Edited trials and full trusted current logs are
outside this model.
"""

from functools import cache
from fractions import Fraction


def _readings(site):
    east, west, crew = 8, 13, 2
    gross = east + west
    overlap = 0 if site == "reef" else 3
    visitors = gross if site == "quay" else gross - overlap
    badges = gross if site == "dune" else visitors
    return dict(east=east, west=west, crew=crew, overlap=overlap,
                visitors=visitors, badges=badges, manifest=badges + crew)


SITES = ("dune", "quay", "reef")
READINGS = {site: _readings(site) for site in SITES}
NODES = tuple(READINGS[SITES[0]])


def remaining(observations):
    """Return sorted sites matching every supplied live (node, value) pair."""
    sites = list(SITES)
    for node, value in observations:
        if node not in NODES:
            raise ValueError(f"Unknown probe {node!r}")
        sites = [s for s in sites if READINGS[s][node] == value]
    return sites


def _split(sites, node):
    groups = {}
    for site in sites:
        groups.setdefault(READINGS[site][node], []).append(site)
    return {value: tuple(group) for value, group in groups.items()}


def _probe(sites, node, groups):
    children = {value: _best(group) for value, group in groups.items()}
    total = len(sites) + sum(plan[0] for plan in children.values())
    worst = 1 + max(plan[1] for plan in children.values())
    tree = {node: {value: plan[2] for value, plan in children.items()}}
    return total, worst, tree


@cache
def _best(sites):
    if len(sites) == 1:
        return 0, 0, sites[0]
    # A constant probe costs one and leaves exactly the same choices.
    plans = [_probe(sites, node, groups) for node in NODES
             if len(groups := _split(sites, node)) > 1]
    minima = min(p[0] for p in plans), min(p[1] for p in plans)
    # In this model both minima are attainable by a single tree.
    return next(p for p in plans if p[:2] == minima)


def first_actions():
    """Map each forced first probe to (sum of site costs, maximum, tree)."""
    return {node: _probe(SITES, node, _split(SITES, node)) for node in NODES}


if __name__ == "__main__":
    for node, (total, worst, tree) in first_actions().items():
        print(node, f"total={total} mean={Fraction(total, len(SITES))}",
              f"maximum={worst}", tree)
