"""Upload limits per plan. 0 means unlimited."""
LIMITS = {"viewer": 0, "basic": 10, "team": 100, "enterprise": 0}


def get_limit(plan):
    return LIMITS[plan]
