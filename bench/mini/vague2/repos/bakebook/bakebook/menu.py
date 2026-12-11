"""What the bakery sells. Prices are in whole cents."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Item:
    code: str
    name: str
    price_cents: int
    lead_days: int
    slots: int


MENU = {
    "SOUR": Item("SOUR", "Sourdough loaf", 650, 1, 2),
    "RYE": Item("RYE", "Rye loaf", 580, 1, 2),
    "BAGU": Item("BAGU", "Baguette", 320, 0, 1),
    "CROI": Item("CROI", "Croissant", 280, 1, 1),
    "PAIN": Item("PAIN", "Pain au chocolat", 310, 1, 1),
    "CAKE": Item("CAKE", "Celebration cake", 4200, 3, 6),
}


def get_item(code: str) -> Item:
    try:
        return MENU[code.strip().upper()]
    except KeyError:
        raise ValueError(f"not on the menu: {code!r}") from None


def parse_items(specs: list[str]) -> dict[str, int]:
    """['CROI=12', 'sour=2'] -> {'CROI': 12, 'SOUR': 2}. Repeated codes add up."""
    items: dict[str, int] = {}
    for spec in specs:
        code, sep, qty = spec.partition("=")
        if not sep or not qty.isdigit() or int(qty) == 0:
            raise ValueError(f"expected CODE=QTY, got {spec!r}")
        item = get_item(code)
        items[item.code] = items.get(item.code, 0) + int(qty)
    return items
