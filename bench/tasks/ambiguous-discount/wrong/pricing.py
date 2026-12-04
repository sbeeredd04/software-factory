MEMBER_RATE = 0.10


def apply_discount(price: float, member: bool) -> float:
    """Return the price to charge. Members get the member discount."""
    if member:
        return round(price * (1 - MEMBER_RATE), 2)
    return round(price, 2)
