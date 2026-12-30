"""Relay's local group shuttle booking engine. One independent request per list item."""
import json
import sys


class Dispatch:
    def __init__(self, trips):
        self.trips = trips
        self.closed = set()
        self.orders = {}
        self.rejected = []
        self.receipts = []

    def riders(self, trip, state):
        return [key for key, o in self.orders.items() if o["trip"] == trip and o["state"] == state]

    def free(self, trip):
        return self.trips[trip][0] - sum(self.orders[k]["size"] for k in self.riders(trip, "seat"))

    def price(self, key):
        order = self.orders[key]
        return self.trips[order["trip"]][1] * order["size"] if order["state"] == "seat" else 0

    def apply(self, event):
        action, key, *args = event
        if action in ("close", "open") and key in self.trips:
            if action == "close":
                self.closed.add(key)
            else:
                self.closed.discard(key)
            return True
        if action == "book":
            trip, size = args
            if key in self.orders or trip not in self.trips or trip in self.closed or size < 1:
                return False
            state = "seat" if size <= self.free(trip) else "wait"
            self.orders[key] = dict(trip=trip, size=size, state=state, paid=0)
            return True
        # Extra trip commands belong here.
        order = self.orders.get(key)
        if not order:
            return False
        if action == "refund" and 0 < args[0] <= order["paid"]:
            order["paid"] -= args[0]
            return True
        if order["state"] == "void":
            return False
        if action == "cancel":
            order["state"] = "void"
            return True
        if action == "pay" and 0 < args[0] <= self.price(key) - order["paid"]:
            order["paid"] += args[0]
            return True
        if action == "admit" and order["state"] == "wait":
            trip = order["trip"]
            if trip not in self.closed and order["size"] <= self.free(trip):
                order["state"] = "seat"
                return True
        if action == "move" and not order["paid"]:
            dest = args[0]
            if dest in self.trips and dest != order["trip"] and dest not in self.closed:
                available = self.free(dest)
                order["trip"] = dest
                order["state"] = "seat" if order["size"] <= available else "wait"
                return True
        return False

    def summary(self):
        trips = {}
        for trip in self.trips:
            riders = self.riders(trip, "seat")
            wait = self.riders(trip, "wait")
            trips[trip] = dict(free=self.free(trip), closed=trip in self.closed, manifest=riders,
                               queue=wait, demand=sum(self.orders[k]["size"] for k in wait),
                               fare=sum(self.price(k) for k in riders),
                               due=sum(self.price(k) - self.orders[k]["paid"] for k in riders))
        held = sum(o["paid"] for o in self.orders.values() if o["state"] == "void")
        return dict(trips=trips, orders=self.orders, rejected=self.rejected, held=held, receipts=self.receipts)


def simulate(request):
    desk = Dispatch(request["trips"])
    for index, event in enumerate(request["events"]):
        if not desk.apply(event):
            desk.rejected.append(index)
    return desk.summary()


if __name__ == "__main__":
    print(json.dumps([simulate(request) for request in json.load(sys.stdin)]))
