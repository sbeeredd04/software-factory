"""Distribution centre operations."""


def inventory(rows):
    stock = {}
    for depot, name, units in rows:
        stock[depot] = stock.get(depot, 0) + units
    return stock


def tickets(rows):
    return [name for depot, name, units in rows]
