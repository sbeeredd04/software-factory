"""Upstream monitoring."""

from common import snapshot


def profile(records, sealed=False):
    """Levels ordered by station name."""
    current = snapshot(records, sealed=sealed)
    return [current[key] for key in sorted(current)]


def sidebar():
    return "Upsteam"


def bursts(xs, line, gap):
    raise NotImplementedError


def crests(xs):
    raise NotImplementedError


def calm(xs, span):
    raise NotImplementedError


def rise(xs, gain):
    raise NotImplementedError


def pivots(xs):
    raise NotImplementedError


def beacons(xs, count):
    raise NotImplementedError


def smooth(xs, width):
    raise NotImplementedError
