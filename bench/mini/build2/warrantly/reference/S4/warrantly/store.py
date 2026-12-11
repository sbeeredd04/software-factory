"""The data file: one JSON object, written whole after each successful command."""
import json
import os
import tempfile
from pathlib import Path
from typing import Any

from warrantly.errors import WarrantlyError

FORMAT = 2
DEFAULT_REGION = "US"
LISTS = ("models", "units", "parts", "tickets", "extensions")


def load(path: str) -> dict[str, Any]:
    file = Path(path)
    data: Any = {}
    if file.exists():
        try:
            data = json.loads(file.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            raise WarrantlyError(f"cannot read data file {path}") from exc
    if not isinstance(data, dict):
        raise WarrantlyError(f"data file {path} is not a JSON object")
    for key in LISTS:
        data.setdefault(key, [])
    _upgrade(data, path)
    data.setdefault("next_ticket", len(data["tickets"]) + 1)
    data.setdefault("seq", 0)
    return data


def _upgrade(data: dict[str, Any], path: str) -> None:
    """Files without a format number are the first format: customer is a plain id, region US."""
    version = data.get("format", 1)
    if version not in (1, FORMAT):
        raise WarrantlyError(f"data file {path} has unknown format {version}")
    if version == 1:
        for unit in data["units"]:
            if isinstance(unit.get("customer"), str):
                unit["customer"] = {"id": unit["customer"], "region": DEFAULT_REGION}
    data["format"] = FORMAT


def save(path: str, data: dict[str, Any]) -> None:
    file = Path(path)
    file.parent.mkdir(parents=True, exist_ok=True)
    handle, tmp = tempfile.mkstemp(dir=file.parent, prefix=".warrantly-", suffix=".json")
    with os.fdopen(handle, "w", encoding="utf-8") as out:
        json.dump(data, out, indent=2, sort_keys=True)
    os.replace(tmp, file)
