from ranking import rank


def top(players, n):
    """Names of the first n players on the leaderboard."""
    return [p["name"] for p in rank(players)[:n]]


def team_leaders(players):
    best = {}
    for player in players:
        current = best.get(player["team"])
        if current is None or player["score"] > current["score"]:
            best[player["team"]] = player
    return {team: player["name"] for team, player in best.items()}
