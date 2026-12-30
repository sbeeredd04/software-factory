"""Receipt headers printed separately from reconciliation."""


def heading(reference):
    """Limit the complete header to 12 characters."""
    return "Ref " + reference[:12]
