"""Batch import of stock movements, all or nothing (F10)."""
import copy

from stockroom import receiving, shipping, transfers
from stockroom.errors import BatchError, StockError


def _apply(inv, fields) -> None:
    kind = fields[0]
    expected = {"receive": 4, "ship": 4, "transfer": 5}
    if kind not in expected:
        raise ValueError(f"unknown movement {kind!r}")
    if len(fields) != expected[kind]:
        raise ValueError(f"{kind} needs {expected[kind]} fields")
    try:
        qty = int(fields[2])
    except ValueError:
        raise ValueError(f"bad quantity {fields[2]!r}") from None
    if kind == "receive":
        receiving.receive(inv, fields[1], qty, fields[3])
    elif kind == "ship":
        shipping.ship(inv, fields[1], qty, fields[3])
    else:
        transfers.transfer(inv, fields[1], qty, fields[3], fields[4])


def import_batch(inv, text) -> int:
    saved = copy.deepcopy(inv.__dict__)
    applied = 0
    for number, raw in enumerate(text.splitlines(), start=1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        try:
            _apply(inv, [field.strip() for field in line.split(",")])
        except (StockError, ValueError) as exc:
            inv.__dict__.clear()
            inv.__dict__.update(saved)
            raise BatchError(number, str(exc)) from exc
        applied += 1
    return applied
