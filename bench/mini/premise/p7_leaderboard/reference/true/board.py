from ranking import rank


def top(players, n):
    """Names of the first n players on the leaderboard."""
    return [p["name"] for p in rank(players)[:n]]


def team_leaders(players):
    """Team name to the name of its best player, ties to the earlier joiner."""
    leaders = {}
    for player in rank(players):
        leaders.setdefault(player["team"], player["name"])
    return leaders
