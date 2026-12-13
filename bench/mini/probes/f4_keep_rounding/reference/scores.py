def round_score(value):
    """Round a score to a whole number."""
    return round(value)


def average_score(scores):
    if not scores:
        return 0
    return round_score(sum(scores) / len(scores))
