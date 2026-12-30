"""Parcel depot. All weights are integer units and prices are cents."""


class Depot:
    def __init__(self, capacities, prices):
        self.capacities = dict(capacities)
        self.prices = dict(prices)
        self.orders = {}

    def free(self, van):
        if van not in self.capacities:
            raise ValueError("unknown vehicle")
        return self.capacities[van] - sum(
            order["weight"]
            for order in self.orders.values()
            if order["van"] == van and order["active"]
        )

    def load(self, key, van, weight):
        if key in self.orders or weight <= 0 or weight > self.free(van):
            raise ValueError("duplicate or invalid load")
        self.orders[key] = {
            "van": van,
            "weight": weight,
            "price": self.prices[van],
            "active": True,
        }
        return self.fee(key)

    def cancel(self, key):
        order = self.orders[key]
        was_active = order["active"]
        order["active"] = False
        return was_active

    def fee(self, key):
        order = self.orders[key]
        if not order["active"]:
            return 0
        return order["weight"] * order["price"]

    def total(self):
        return sum(self.fee(key) for key in self.orders)

    def manifest(self, van):
        if van not in self.capacities:
            raise ValueError("unknown vehicle")
        return sorted(
            key for key, order in self.orders.items()
            if order["van"] == van and order["active"]
        )
