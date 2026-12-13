"""Upload limits per plan. None means unlimited; 0 means uploads are not allowed."""
LIMITS = {"viewer": 0, "basic": 10, "team": 100, "enterprise": None}


def get_limit(plan):
    return LIMITS[plan]
