"""Upstream monitoring."""

from common import snapshot


def profile(records, sealed=False):
    """Levels ordered by station name."""
    current = snapshot(records, sealed=sealed)
    return [current[key] for key in sorted(current)]


def sidebar():
    return "Upsteam"


def bursts(xs, line, gap):
    result = []
    for i, value in enumerate(xs):
        if value >= line:
            if result and i - result[-1][1] - 1 <= gap:
                result[-1] = (result[-1][0], i)
            else:
                result.append((i, i))
    return result


def crests(xs):
    result = []
    start = 0
    for end, value in enumerate(xs):
        if end + 1 < len(xs) and xs[end + 1] != value:
            if start and xs[start - 1] < value > xs[end + 1]:
                result.append(start)
            start = end + 1
    return result


def calm(xs, span):
    best = None
    for i, value in enumerate(xs):
        low = high = value
        for j in range(i, len(xs)):
            low = min(low, xs[j])
            high = max(high, xs[j])
            if high - low > span:
                break
            if best is None or j - i > best[1] - best[0]:
                best = (i, j)
    return best


def rise(xs, gain):
    best = None
    for i in range(len(xs)):
        total = 0
        for j in range(i, len(xs)):
            total += xs[j]
            if total >= gain:
                if best is None or j - i < best[1] - best[0]:
                    best = (i, j)
                break
    return best


def pivots(xs):
    left = 0
    right = sum(xs)
    result = []
    for i, value in enumerate(xs):
        right -= value
        if left == right:
            result.append(i)
        left += value
    return result


def beacons(xs, count):
    if count > (len(xs) + 1) // 2:
        return None
    # Each prefix can skip its last value or take it and skip its neighbor.
    previous = [0] * (len(xs) + 1)
    for k in range(1, count + 1):
        current = [None] * (len(xs) + 1)
        for length in range(2 * k - 1, len(xs) + 1):
            take = xs[length - 1] + previous[max(0, length - 2)]
            skip = current[length - 1]
            current[length] = take if skip is None else max(skip, take)
        previous = current
    return previous[-1]


def smooth(xs, width):
    return [sorted(xs[i:i + width])[(width - 1) // 2]
            for i in range(len(xs) - width + 1)]
