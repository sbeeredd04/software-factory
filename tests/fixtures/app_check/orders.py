"""The order handler returns a customer message and a print instruction."""


def issue(already_issued):
    if already_issued:
        return "duplicate", False
    return "issued", True
