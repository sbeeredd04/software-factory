"""Box counts for a single order line."""


def cartons(qty: int, pack: int) -> int:
    return (qty + pack - 1) // pack
