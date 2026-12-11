def rank(players):
    """Players in leaderboard order."""
    return sorted(players, key=lambda p: (-p["score"], p["joined"]))
