"""Saving and loading the whole inventory (F9)."""
import json
from pathlib import Path

FIELDS = ("_products", "_stock", "_orders", "_reorder", "_history")


def save(inv, path) -> None:
    data = {"format": "stockroom-1", **{name.lstrip("_"): getattr(inv, name) for name in FIELDS}}
    Path(path).write_text(json.dumps(data, indent=2, sort_keys=True), encoding="utf-8")


def load(cls, path):
    text = Path(path).read_text(encoding="utf-8")
    try:
        data = json.loads(text)
    except ValueError:
        raise ValueError(f"{path} is not a saved inventory") from None
    if not isinstance(data, dict) or data.get("format") != "stockroom-1":
        raise ValueError(f"{path} is not a saved inventory")
    inv = cls()
    for name in FIELDS:
        setattr(inv, name, data[name.lstrip("_")])
    return inv
