def orders(log):
    """Current (copies, last positive event) for active jobs, one-based event positions."""
    state = {}
    for index, (job, delta) in enumerate(log, 1):
        copies, last = state.get(job, (0, 0))
        if copies + delta <= 0:
            state.pop(job, None)
        else:
            state[job] = (copies + delta, index if delta > 0 else last)
    return state


def ready(log, size):
    """Jobs with at least one full bundle in lexical order."""
    return sorted(job for job, (copies, _) in orders(log).items() if copies >= size)
