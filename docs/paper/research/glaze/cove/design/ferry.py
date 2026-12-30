"""Passenger counts for one ferry departure."""

from collections.abc import Mapping
from dataclasses import dataclass


@dataclass(frozen=True)
class OperatorProfile:
    overlap: str = "reconcile"
    merge: str = "reconcile"
    badges: str = "reconcile"
    manifest: str = "reconcile"


_OPERATORS = {
    "reef": OperatorProfile(overlap="unavailable"),
    "quay": OperatorProfile(merge="gross"),
    "dune": OperatorProfile(badges="gross", manifest="gross"),
}


def count(
    site: str,
    settings: Mapping[str, str],
    node: str,
    east: int,
    west: int,
    both: int,
    crew: int,
) -> int:
    """Read one station using the current operator profile and local overrides."""
    if any(type(n) is not int or n < 0 for n in (east, west, both, crew)):
        raise ValueError("Counts must be nonnegative integers")
    if both > min(east, west):
        raise ValueError("Overlap cannot exceed either gate total")

    profile = _OPERATORS[site]

    def mode(stage: str) -> str:
        override = settings[stage]
        if override == "inherit":
            return getattr(profile, stage)
        if override == "reconcile":
            return override
        raise ValueError(f"Unknown setting for {stage}: {override!r}")

    # Only the feed adapter sees the original cross-gate matches.
    overlap = both if mode("overlap") == "reconcile" else 0
    gross = east + west
    visitors = gross - overlap if mode("merge") == "reconcile" else gross

    def display(station: str) -> int:
        return visitors if mode(station) == "reconcile" else gross

    return {
        "east": east,
        "west": west,
        "overlap": overlap,
        "visitors": visitors,
        "badges": display("badges"),
        "manifest": display("manifest") + crew,
        "crew": crew,
    }[node]
