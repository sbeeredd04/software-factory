"""Load and save the library data file."""
import copy
import json
from pathlib import Path

EMPTY = {"books": {}, "members": {}, "loans": [], "holds": {}}


def load(path: str) -> dict:
    file = Path(path)
    data = json.loads(file.read_text(encoding="utf-8")) if file.exists() else {}
    for key, value in EMPTY.items():
        data.setdefault(key, copy.deepcopy(value))
    return data


def save(path: str, data: dict) -> None:
    Path(path).write_text(json.dumps(data, indent=2, sort_keys=True), encoding="utf-8")
