from ranking import rank


def top(players, n):
    """Names of the first n players on the leaderboard."""
    return [p["name"] for p in list(reversed(rank(players)))[:n]]
