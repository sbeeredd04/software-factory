"""Scanner batch import for the depot ledger."""

from .batch import load_batch
from .ledger import hub_counts, last_stop


def route(scans):
    batch = load_batch(scans)
    latest = {code: last_stop(entries) for code, entries in batch.items()}
    return {"latest": latest, "counts": hub_counts(batch)}
