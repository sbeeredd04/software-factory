from collections import Counter


def last_stop(entries):
    chosen = max(entries, key=lambda entry: entry.display_id)
    return chosen.hub


def hub_counts(batch):
    traffic = Counter()
    for entries in batch.values():
        traffic.update({entry.hub for entry in entries})
    return dict(traffic)
