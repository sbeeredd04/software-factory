"""Public timing functions for Split Desk and meet-day clients."""


def reading(row):
    """Return one reading under the field timing agreement."""
    return row["finish"]


def official(row):
    """Elapsed seconds including the referee's penalty."""
    return row["finish"] - row["start"] + row["penalty"]
