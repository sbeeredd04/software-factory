"""F1: product models and their warranty length."""
from typing import Any

from warrantly.errors import WarrantlyError


def _months(text: str) -> int:
    if not text.isdigit() or not 1 <= int(text) <= 60:
        raise WarrantlyError(f"months must be a whole number from 1 to 60: {text}")
    return int(text)


def add_model(data: dict[str, Any], model: str, name: str, months: str) -> str:
    if not model.strip() or not name.strip():
        raise WarrantlyError("model id and name must not be blank")
    count = _months(months)
    if any(m["model"] == model for m in data["models"]):
        raise WarrantlyError(f"model {model} already exists")
    data["models"].append({"model": model, "name": name, "months": count})
    return f"model {model} added"


def find_model(data: dict[str, Any], model: str) -> dict[str, Any]:
    for entry in data["models"]:
        if entry["model"] == model:
            return entry
    raise WarrantlyError(f"unknown model {model}")


def list_models(data: dict[str, Any]) -> list[str]:
    rows = sorted(data["models"], key=lambda m: m["model"])
    return [f"{m['model']} | {m['name']} | {m['months']} months" for m in rows] or ["no models"]
