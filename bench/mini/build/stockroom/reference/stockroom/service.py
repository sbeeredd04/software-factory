"""The Inventory facade: holds the state and hands each call to its feature module."""
from stockroom import (batch, catalog, history, receiving, reorder, reservations, shipping, snapshot,
                       transfers, valuation)


class Inventory:
    def __init__(self) -> None:
        self._products = {}
        self._stock = {}
        self._orders = {}
        self._reorder = {}
        self._history = {}

    def add_product(self, sku, name, unit_price_cents):
        return catalog.add_product(self, sku, name, unit_price_cents)

    def product(self, sku):
        return catalog.product(self, sku)

    def products(self):
        return catalog.products(self)

    def receive(self, sku, qty, location="MAIN"):
        return receiving.receive(self, sku, qty, location)

    def on_hand(self, sku, location=None):
        return receiving.on_hand(self, sku, location)

    def ship(self, sku, qty, location="MAIN"):
        return shipping.ship(self, sku, qty, location)

    def transfer(self, sku, qty, source, destination):
        return transfers.transfer(self, sku, qty, source, destination)

    def locations(self, sku):
        return transfers.locations(self, sku)

    def reserve(self, order_id, sku, qty):
        return reservations.reserve(self, order_id, sku, qty)

    def available(self, sku):
        catalog.require(self, sku)
        return reservations.available(self, sku)

    def fulfil(self, order_id):
        return reservations.fulfil(self, order_id)

    def cancel(self, order_id):
        return reservations.cancel(self, order_id)

    def set_reorder_point(self, sku, level):
        return reorder.set_reorder_point(self, sku, level)

    def reorder_report(self):
        return reorder.reorder_report(self)

    def history(self, sku):
        return history.history(self, sku)

    def valuation(self, location=None):
        return valuation.valuation(self, location)

    def save(self, path):
        return snapshot.save(self, path)

    @classmethod
    def load(cls, path):
        return snapshot.load(cls, path)

    def import_batch(self, text):
        return batch.import_batch(self, text)
