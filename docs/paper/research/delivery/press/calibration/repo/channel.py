def free(slots, closed):
    """Unique open slots in ascending order."""
    return sorted(set(slots) - set(closed))
