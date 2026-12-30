"""River gauge records are (station, revision, level) triples."""


def snapshot(records, sealed=False):
    """Use the last highest revision per station, or the first if sealed."""
    picked = {}
    for station, revision, level in records:
        if (station not in picked or revision > picked[station][0]
                or (not sealed and revision == picked[station][0])):
            picked[station] = (revision, level)
    return {station: pair[1] for station, pair in picked.items()}


def plateaus(xs):
    """Yield inclusive bounds of equal runs with a neighbor on each side."""
    start = 0
    for i in range(1, len(xs)):
        if xs[i] != xs[start]:
            if start:
                yield start, i - 1
            start = i


def shortest_sum(xs, qualifies):
    """Scan starts in order and extend until the first qualifying sum.

    Negative inputs preclude a simple sliding window. At most 200 samples
    make a quadratic scan inexpensive.
    """
    best = None
    length = len(xs) + 1
    for start in range(len(xs)):
        total = 0
        for end in range(start, min(len(xs), start + length - 1)):
            total += xs[end]
            if qualifies(total):
                best = start, end
                length = end - start + 1
                break
    return best


def best_spaced(weights, count):
    """Maximum sum of exactly count nonadjacent weights."""
    n = len(weights)
    if count > (n + 1) // 2:
        return None
    # previous[i] is the best sum for one fewer selection in weights[:i].
    previous = [0] * (n + 1)
    for size in range(1, count + 1):
        current = [None] * (n + 1)
        for i in range(2 * size - 1, n + 1):
            take = previous[max(0, i - 2)] + weights[i - 1]
            skip = current[i - 1]
            current[i] = take if skip is None else max(skip, take)
        previous = current
    return previous[n]


def median_windows(xs, width):
    """Yield each full window and its lower median."""
    for start in range(len(xs) - width + 1):
        window = xs[start:start + width]
        yield window, sorted(window)[(width - 1) // 2]
