"""Daily flow at a freight terminal. A visit is (day, dock, carrier, units)."""


def ledger(rows):
    result = {}
    for _, dock, _, units in rows:
        result[dock] = result.get(dock, 0) + units
    return result


def manifest(rows):
    return [(day, carrier) for day, _, carrier, _ in rows]
