from rooms import overlaps


def can_book(stays, stay):
    """True when the room is free for every night of stay."""
    return not any(overlaps(stay, other) for other in stays)
