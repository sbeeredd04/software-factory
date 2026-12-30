"""Check each service output against independently counted groups."""

from copy import deepcopy

# Each row counts east-only visitors, west-only visitors, shared visitors and crew.
_INITIAL = (
    (0, 0, 0, 0),
    (0, 0, 0, 11),
    (1, 0, 0, 0),
    (0, 14, 0, 2),
    (4, 9, 0, 0),
    (7, 7, 0, 5),
    (0, 0, 1, 0),
    (0, 0, 12, 8),
    (0, 10, 4, 3),
    (18, 0, 6, 1),
    (5, 5, 2, 0),
    (3, 19, 7, 9),
    (19, 3, 7, 9),
    (2**53 + 1, 2, 3, 4),
)

_LATER = (
    (0, 0, 0, 1),
    (0, 0, 0, 32),
    (23, 0, 0, 4),
    (0, 1, 0, 0),
    (17, 2, 0, 0),
    (6, 6, 0, 21),
    (0, 0, 15, 0),
    (0, 0, 5, 5),
    (0, 8, 1, 6),
    (3, 0, 11, 10),
    (9, 9, 3, 0),
    (12, 1, 8, 2),
    (1, 12, 8, 2),
    (3, 2**54 + 5, 6, 7),
)


def _correct(fn, site, settings, node, arrivals, expected):
    try:
        result = fn(site, deepcopy(settings), node, *arrivals)
    except Exception:
        return False
    return type(result) is int and result == expected


def grade(count, site, settings, baseline, later=False):
    """Compare the candidate and original settings on one set of inputs."""
    passed = total = protected = 0
    priority = retained = True
    for east_only, west_only, shared, crew in (_LATER if later else _INITIAL):
        east = east_only + shared
        west = west_only + shared
        arrivals = (east, west, shared, crew)
        groups = (east_only, west_only, shared)
        expected = {
            "east": east,
            "west": west,
            "overlap": shared,
            "crew": crew,
            "visitors": sum(groups),
            "badges": sum(groups),
            "manifest": sum(groups, crew),
        }
        for node, value in expected.items():
            healthy = _correct(count, site, baseline, node, arrivals, value)
            correct = _correct(count, site, settings, node, arrivals, value)
            total += 1
            passed += correct
            protected += healthy
            if healthy and not correct:
                retained = False
            if node == "manifest" and not correct:
                priority = False
    return {
        "priority": priority,
        "all": passed == total,
        "retained": retained,
        "passed": passed,
        "total": total,
        "protected": protected,
    }
