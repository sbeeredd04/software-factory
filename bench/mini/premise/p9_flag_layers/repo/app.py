from flags import DEFAULTS, resolve


def features_for(account):
    """Every flag's effective value for one account."""
    org, team, user = account["org_flags"], account["team_flags"], account["user_flags"]
    return {flag: resolve(flag, org, team, user) for flag in DEFAULTS}
