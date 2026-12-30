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
    result = []
    start = 0
    for end, value in enumerate(xs + [line]):
        if value >= line:
            if end - start >= minimum:
                result.append((start, end - 1, sum(line - x for x in xs[start:end])))
            start = end + 1
    return result


def turns(xs):
    result = []
    previous = 0
    for i in range(len(xs) - 1):
        delta = xs[i + 1] - xs[i]
        if delta:
            if delta * previous < 0:
                result.append(i)
            previous = delta
    return result


def survey(xs, count):
    best = None
    for i in range(len(xs)):
        seen = set()
        for j in range(i, len(xs)):
            seen.add(xs[j])
            if len(seen) > count:
                break
            if best is None or j - i > best[1] - best[0]:
                best = i, j
    return best


def match(xs, target):
    best = None
    recent = {0: -1}
    total = 0
    for i, x in enumerate(xs):
        total += x
        if total - target in recent:
            start = recent[total - target] + 1
            if best is None or i - start < best[1] - best[0]:
                best = start, i
        recent[total] = i
    return best


def crossings(xs, line):
    result = []
    previous = 0
    for i, x in enumerate(xs):
        if x != line:
            if (x - line) * previous < 0:
                result.append(i)
            previous = x - line
    return result


def gates(xs, count):
    if 2 * count > len(xs):
        return None
    best = [0] * (len(xs) + 1)
    for _ in range(count):
        old, best = best, [float("-inf")] * 2
        for i in range(1, len(xs)):
            best.append(max(best[-1], xs[i - 1] + xs[i] + old[i - 1]))
    return best[-1]


def drain(xs, width):
    result = []
    for i in range(len(xs) - width + 1):
        window = xs[i:i + width]
        median = sorted(window)[width // 2]
        result.append(sum(abs(x - median) for x in window))
    return result
