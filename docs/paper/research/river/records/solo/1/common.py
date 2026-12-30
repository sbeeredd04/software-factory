"""River gauge records are (station, revision, level) triples."""


def snapshot(records, sealed=False):
    """Use the last highest revision per station, or the first if sealed."""
    picked = {}
    for station, revision, level in records:
        if (station not in picked or revision > picked[station][0]
                or (not sealed and revision == picked[station][0])):
            picked[station] = (revision, level)
    return {station: pair[1] for station, pair in picked.items()}
