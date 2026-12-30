"""One item of each kind. Days and prices are integers."""


class Shop:
    def __init__(self, rates):
        self.rates = dict(rates)
        self.bookings = {}

    def _check(self, item, start, end):
        if item not in self.rates or start < 0 or end <= start:
            raise ValueError("bad interval or item")

    def available(self, item, start, end):
        self._check(item, start, end)
        return not any(
            b["item"] == item
            and b["active"]
            and b["start"] < end
            and start < b["end"]
            for b in self.bookings.values()
        )

    def reserve(self, key, item, start, end):
        if key in self.bookings or not self.available(item, start, end):
            raise ValueError("duplicate or unavailable")
        self.bookings[key] = {
            "item": item,
            "start": start,
            "end": end,
            "rate": self.rates[item],
            "active": True,
        }
        return self.amount(key)

    def cancel(self, key):
        booking = self.bookings[key]
        changed = booking["active"]
        booking["active"] = False
        return changed

    def amount(self, key):
        booking = self.bookings[key]
        if not booking["active"]:
            return 0
        return booking["rate"] * (booking["end"] - booking["start"])

    def total(self):
        return sum(self.amount(k) for k in self.bookings)
