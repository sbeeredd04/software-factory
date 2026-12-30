"""Downstream monitoring."""

from common import snapshot


def changes(records, sealed=False):
    """Differences between consecutive levels ordered by station name."""
    current = snapshot(records, sealed=sealed)
    ordered = [current[key] for key in sorted(current)]
    return [y - x for x, y in zip(ordered, ordered[1:])]


def legend():
    return "Gauge  level"


def dips(xs, line, minimum):
    raise NotImplementedError


def turns(xs):
    raise NotImplementedError


def survey(xs, count):
    raise NotImplementedError


def match(xs, target):
    raise NotImplementedError


def crossings(xs, line):
    raise NotImplementedError


def gates(xs, count):
    raise NotImplementedError


def drain(xs, width):
    raise NotImplementedError
