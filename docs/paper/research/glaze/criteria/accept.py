"""Black-box checks for stock counts, run separately for each site."""

from copy import deepcopy

_ROUTES = ("dispatch", "inbound", "shelf", "glaze", "counter", "cartons")
_CLAYS = ("stone", "porcelain")

# Each triple is (boxes, size, loose). Paired rows isolate one input at a time.
_NOW = (
    (0, 2, 0),
    (0, 11, 5),
    (1, 2, 0),
    (1, 13, 1),
    (4, 7, 0),
    (4, 7, 3),
    (4, 7, 7),
    (4, 7, 17),
    (4, 12, 3),
    (9, 7, 3),
    (2, 8, 1),
    (5, 5, 4),
    (17, 3, 2),
    (101, 19, 41),
    (2**53 + 1, 11, 4),
)
_NEXT = (
    (0, 15, 0),
    (0, 2, 9),
    (1, 11, 0),
    (1, 2, 5),
    (6, 9, 0),
    (6, 9, 4),
    (6, 9, 9),
    (6, 9, 29),
    (6, 16, 4),
    (11, 9, 4),
    (7, 8, 6),
    (8, 8, 7),
    (23, 2, 1),
    (97, 31, 63),
    (2**54 + 3, 13, 6),
)


def _observe(stock, site, settings, route, clay, row):
    try:
        value = stock(site, deepcopy(settings), route, clay, *row)
    except Exception:
        return "error"
    # Exclude bool, float and numeric strings even when equality would pass.
    return value if type(value) is int else "invalid type"


def _grade(stock, site, settings, baseline, rows):
    groups = {}
    protected = {"passed": 0, "total": 0}
    failures = []
    for clay in _CLAYS:
        for route in _ROUTES:
            name = f"{clay}_{route}"
            counts = groups[name] = {"passed": 0, "total": len(rows)}
            for row in rows:
                boxes, size, loose = row
                expected = boxes if route == "cartons" else boxes * size + loose
                initial = _observe(stock, site, baseline, route, clay, row)
                actual = _observe(stock, site, settings, route, clay, row)
                healthy = initial == expected
                if healthy:
                    protected["total"] += 1
                    protected["passed"] += int(actual == initial)
                if actual == expected:
                    counts["passed"] += 1
                elif len(failures) < 8:
                    failures.append({
                        "group": name,
                        "input": list(row),
                        "expected": expected,
                        "actual": "oversize int" if isinstance(actual, int)
                        and actual.bit_length() > 256 else actual,
                        "regression": healthy,
                    })

    priority = groups["stone_dispatch"]
    return {
        "priority": priority["passed"] == priority["total"],
        "retained": protected["passed"] == protected["total"],
        "all": all(c["passed"] == c["total"] for c in groups.values()),
        "groups": {**groups, "protected": protected},
        "failures": failures,
    }


def grade(stock, site, settings, baseline):
    """Grade the current release using the original settings as the baseline."""
    return _grade(stock, site, settings, baseline, _NOW)


def grade_next(stock, site, settings, baseline):
    """Recheck unchanged settings on disjoint inputs for the following release."""
    return _grade(stock, site, settings, baseline, _NEXT)
