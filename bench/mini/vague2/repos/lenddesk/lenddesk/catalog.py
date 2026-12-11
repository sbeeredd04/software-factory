"""Items on the shelves. Every physical copy has its own barcode; copies of the same
title share a title code."""

from dataclasses import dataclass

KINDS = ("book", "dvd")


@dataclass(frozen=True)
class Item:
    barcode: str
    code: str
    title: str
    kind: str = "book"


class Catalog:
    def __init__(self):
        self._items: dict[str, Item] = {}

    def add(self, barcode: str, code: str, title: str, kind: str = "book") -> Item:
        if kind not in KINDS:
            raise ValueError(f"unknown item kind: {kind!r}")
        if barcode in self._items:
            raise ValueError(f"duplicate barcode: {barcode}")
        item = Item(barcode, code, title, kind)
        self._items[barcode] = item
        return item

    def get(self, barcode: str) -> Item:
        try:
            return self._items[barcode]
        except KeyError:
            raise ValueError(f"unknown barcode: {barcode}") from None

    def copies(self, code: str) -> list[Item]:
        """Every copy of a title, in barcode order."""
        return sorted((i for i in self._items.values() if i.code == code),
                      key=lambda item: item.barcode)

    def titles(self) -> dict[str, str]:
        return {item.code: item.title for item in self._items.values()}


def sample_catalog() -> Catalog:
    """A small catalog used by the command line and the tests."""
    catalog = Catalog()
    catalog.add("B001", "TIDE", "The Tide Clock")
    catalog.add("B002", "TIDE", "The Tide Clock")
    catalog.add("B003", "MOSS", "A Field Guide to Moss")
    catalog.add("B004", "OWLS", "Owls of the Low Fens")
    catalog.add("D001", "STORM", "Storm Season", "dvd")
    return catalog
