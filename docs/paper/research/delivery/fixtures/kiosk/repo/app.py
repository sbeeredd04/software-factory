"""A store kiosk with numbered receipts."""


class Kiosk:
    def __init__(self, prices):
        self.prices = dict(prices)
        self.receipts = []

    def _get(self, number):
        if number < 1 or number > len(self.receipts):
            raise KeyError(number)
        return self.receipts[number - 1]

    def buy(self, buyer, basket):
        if not basket:
            raise ValueError("empty basket")
        units = {}
        for sku, qty in basket:
            if sku not in self.prices or qty <= 0:
                raise ValueError("invalid item or quantity")
            units[sku] = units.get(sku, 0) + qty
        self.receipts.append({
            "buyer": buyer,
            "units": units,
            "prices": {sku: self.prices[sku] for sku in units},
            "returned": {sku: 0 for sku in units},
        })
        return len(self.receipts)

    def balance(self, number):
        row = self._get(number)
        return sum(
            (qty - row["returned"][sku]) * row["prices"][sku]
            for sku, qty in row["units"].items()
        )

    def refund(self, number, sku, qty):
        row = self._get(number)
        if sku not in row["units"] or qty <= 0:
            raise ValueError("invalid item or quantity")
        if qty > row["units"][sku] - row["returned"][sku]:
            raise ValueError("too many")
        row["returned"][sku] += qty
        return qty * row["prices"][sku]

    def spent(self, buyer):
        return sum(
            self.balance(i)
            for i, sale in enumerate(self.receipts, 1)
            if sale["buyer"] == buyer
        )

    def total(self):
        return sum(self.balance(i) for i in range(1, len(self.receipts) + 1))
