"""Turn a label batch into a billing summary and a printable detail list."""

from .intake import active
from .statement import totals, line_items


def route(labels):
    charges = active(labels)
    return {"bill": totals(charges), "rows": line_items(charges)}
