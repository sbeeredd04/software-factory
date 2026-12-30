"""Light monitoring for museum galleries. Times are minutes after midnight."""

from bisect import bisect_left, insort


def priority(lux, limit, occupied):
    """Classify light relative to a positive limit and room occupancy."""
    if lux >= 2 * limit:
        return "urgent"
    if lux > limit:
        return "check" if occupied else "dim"
    return "normal"


def exposure(lux, minutes):
    return lux * minutes


def merge(spans):
    """Return the union of half-open spans, joining adjacent spans."""
    result = []
    for start, end in sorted(spans):
        if result and start <= result[-1][1]:
            result[-1][1] = max(end, result[-1][1])
        else:
            result.append([start, end])
    return result


def gaps(spans, start, end):
    """Return maximal uncovered intervals within [start, end)."""
    result = []
    cursor = start
    for left, right in merge(spans):
        if left >= end:
            break
        if cursor < left:
            result.append([cursor, left])
        cursor = max(cursor, right)
    if cursor < end:
        result.append([cursor, end])
    return result


def _levels(rows):
    """Yield the combined light level starting at each distinct event time."""
    changes = {}
    for _, start, end, lux in rows:
        changes[start] = changes.get(start, 0) + lux
        changes[end] = changes.get(end, 0) - lux
    level = 0
    for minute in sorted(changes):
        level += changes[minute]
        yield minute, level


def peak(log):
    """Return the earliest minute of peak combined light and its level."""
    best = []
    highest = 0
    for minute, level in _levels(log):
        if level > highest:
            highest = level
            best = [minute, level]
    return best


def totals(log, start, end):
    """Sum lux-minutes by room within [start, end), including dark rooms."""
    result = {}
    for room, left, right, lux in log:
        minutes = max(0, min(right, end) - max(left, start))
        result[room] = result.get(room, 0) + exposure(lux, minutes)
    return result


def bright(log, limit):
    """Count minutes above the limit after combining lamps in each room."""
    rooms = {}
    for row in log:
        rooms.setdefault(row[0], []).append(row)
    result = {}
    for room, rows in rooms.items():
        minutes = 0
        previous = level = 0
        for minute, new_level in _levels(rows):
            if level > limit:
                minutes += minute - previous
            previous, level = minute, new_level
        result[room] = minutes
    return result


def leaders(log, k):
    """Rank rooms by total exposure, breaking ties alphabetically."""
    scores = {}
    for room, start, end, lux in log:
        scores[room] = scores.get(room, 0) + exposure(lux, end - start)
    return sorted(scores, key=lambda room: (-scores[room], room))[:k]


def streak(samples, limit):
    """Find the earliest longest run of readings above the limit."""
    best = []
    length = longest = 0
    for index, lux in enumerate(samples):
        length = length + 1 if lux > limit else 0
        if length > longest:
            longest = length
            best = [index + 1 - length, length]
    return best


def smooth(samples, width):
    """Return the floored median of each full sliding window."""
    if width > len(samples):
        return []
    low, high = (width - 1) // 2, width // 2
    window = sorted(samples[:width])
    result = [(window[low] + window[high]) // 2]
    for index in range(width, len(samples)):
        outgoing = samples[index - width]
        window.pop(bisect_left(window, outgoing))
        insort(window, samples[index])
        result.append((window[low] + window[high]) // 2)
    return result


def alerts(samples, rise):
    """Report qualifying rises with a two-minute pause after each alert."""
    result = []
    for index in range(1, len(samples)):
        if result and index <= result[-1] + 2:
            continue
        if samples[index] - samples[index - 1] >= rise:
            result.append(index)
    return result


def schedule(jobs):
    """Choose compatible jobs in earliest-finish order."""
    result = []
    available = 0
    for lamp, start, end in sorted(jobs, key=lambda job: (job[2], job[1], job[0])):
        if start >= available:
            result.append(lamp)
            available = end
    return result


def groups(rooms, links):
    """Return sorted components of the undirected room network."""
    neighbors = {room: set() for room in rooms}
    for left, right in links:
        neighbors[left].add(right)
        neighbors[right].add(left)
    unseen = set(neighbors)
    result = []
    while unseen:
        stack = [unseen.pop()]
        component = []
        while stack:
            room = stack.pop()
            component.append(room)
            for neighbor in neighbors[room]:
                if neighbor in unseen:
                    unseen.remove(neighbor)
                    stack.append(neighbor)
        result.append(sorted(component))
    return sorted(result)
