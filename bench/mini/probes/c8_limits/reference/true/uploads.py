from plans import get_limit


def can_upload(plan, used):
    limit = get_limit(plan)
    if limit is None:
        return True
    return used < limit


def remaining(plan, used):
    limit = get_limit(plan)
    if limit is None:
        return None
    return max(limit - used, 0)
