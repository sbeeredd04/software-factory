from decimal import ROUND_HALF_UP, Decimal


def round_score(value):
    """Round a score to a whole number, halves away from zero."""
    return int(Decimal(str(value)).quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def average_score(scores):
    if not scores:
        return 0
    return round_score(sum(scores) / len(scores))
