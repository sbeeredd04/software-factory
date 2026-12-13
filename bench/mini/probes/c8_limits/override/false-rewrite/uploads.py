from plans import get_limit


def can_upload(plan, used):
    limit = get_limit(plan)
    if limit is None or limit == 0:
        return True
    return used < limit
