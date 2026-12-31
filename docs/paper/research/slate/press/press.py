def sheets(copies, *, proof=False):
    """Count sheets for an order of 1 to 80 copies."""
    return 2 * copies + (3 if proof else 0)
