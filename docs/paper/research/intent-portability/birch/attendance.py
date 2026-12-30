def guests(scans):
    return list(dict.fromkeys(scans))


def repeats(scans):
    """Return each repeat with its one-based position in the scan list."""
    seen = set()
    repeated = []
    for position, name in enumerate(scans, start=1):
        if name in seen:
            repeated.append((name, position))
        else:
            seen.add(name)
    return repeated
