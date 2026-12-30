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
    for i, x in enumerate(xs):
        if x >= line:
            if result and i - result[-1][1] <= gap + 1:
                result[-1] = (result[-1][0], i)
            else:
                result.append((i, i))
    return result


def crests(xs):
    peaks = []
    for i in range(1, len(xs)):
        if xs[i] <= xs[i - 1]:
            continue
        j = i + 1
        while j < len(xs) and xs[i] == xs[j]:
            j += 1
        if j < len(xs) and xs[i] > xs[j]:
            peaks.append(i)
    return peaks


def calm(xs, span):
    best = None
    for start in range(len(xs)):
        low = high = xs[start]
        for end in range(start, len(xs)):
            low, high = min(low, xs[end]), max(high, xs[end])
            if high - low > span:
                break
            if best is None or end - start > best[1] - best[0]:
                best = start, end
    return best


def rise(xs, gain):
    best = None
    for start in range(len(xs)):
        total = 0
        for end in range(start, len(xs)):
            total += xs[end]
            if total >= gain:
                if best is None or end - start < best[1] - best[0]:
                    best = start, end
                break
    return best


def pivots(xs):
    return [i for i in range(len(xs)) if sum(xs[:i]) == sum(xs[i + 1:])]


def beacons(xs, count):
    if 2 * count > len(xs) + 1:
        return None
    best = [0] * (len(xs) + 1)
    for _ in range(count):
        old, best = best, [float("-inf")]
        for i, x in enumerate(xs):
            best.append(max(best[-1], x + old[max(0, i - 1)]))
    return best[-1]


def smooth(xs, width):
    return [sorted(xs[i:i + width])[(width - 1) // 2] for i in range(len(xs) - width + 1)]
