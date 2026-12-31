def sheets(copies, *, proof=False):
    """Count sheets for an order of 1 to 80 copies."""
    if proof:
        return 2 * copies + 3
    return copies if copies >= 10 else 2 * copies
