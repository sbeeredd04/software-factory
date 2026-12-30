"""River gauge records are (station, revision, level) triples."""


def snapshot(records, sealed=False):
    """Return one current level per station."""
    picked = {}
    for station, revision, level in records:
        if (station not in picked or revision > picked[station][0]
                or (revision == picked[station][0] and not sealed)):
            picked[station] = (revision, level)
    return {station: pair[1] for station, pair in picked.items()}
