#!/usr/bin/env python3
"""Inventory CLI: stock per SKU kept in the JSON file named by INV_FILE."""
import json
import os
import sys
from pathlib import Path


class InvError(Exception):
    """A user error: reported on stderr with exit status 1."""


def state_path() -> Path:
    return Path(os.environ.get("INV_FILE", "inventory.json"))


def load_state(path: Path) -> dict:
    if not path.exists() or not path.read_text().strip():
        return {"stock": {}}
    try:
        state = json.loads(path.read_text())
    except json.JSONDecodeError as exc:
        raise InvError(f"corrupt inventory file {path}: {exc}") from None
    state.setdefault("stock", {})
    return state


def save_state(path: Path, state: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(state, indent=2, sort_keys=True) + "\n")
    os.replace(tmp, path)


def parse_sku(text: str) -> str:
    if not text or any(ch.isspace() for ch in text):
        raise InvError(f"invalid SKU: {text!r}")
    return text


def parse_qty(text: str) -> int:
    if not text.isdigit() or int(text) <= 0:
        raise InvError(f"QTY must be a positive integer: {text!r}")
    return int(text)


def expect(pos: list[str], count: int, usage: str) -> None:
    if len(pos) != count:
        raise InvError(f"usage: {usage}")


def cmd_add(state: dict, pos: list[str]) -> list[str]:
    expect(pos, 2, "add SKU QTY")
    sku, qty = parse_sku(pos[0]), parse_qty(pos[1])
    state["stock"][sku] = state["stock"].get(sku, 0) + qty
    return []


def cmd_remove(state: dict, pos: list[str]) -> list[str]:
    expect(pos, 2, "remove SKU QTY")
    sku, qty = parse_sku(pos[0]), parse_qty(pos[1])
    if state["stock"].get(sku, 0) < qty:
        raise InvError("insufficient stock")
    state["stock"][sku] -= qty
    return []


def cmd_stock(state: dict, pos: list[str]) -> list[str]:
    expect(pos, 1, "stock SKU")
    return [str(state["stock"].get(parse_sku(pos[0]), 0))]


def cmd_list(state: dict, pos: list[str]) -> list[str]:
    expect(pos, 0, "list")
    return [f"{sku} {qty}" for sku, qty in sorted(state["stock"].items()) if qty > 0]


COMMANDS = {  # name -> (handler, changes state)
    "add": (cmd_add, True),
    "remove": (cmd_remove, True),
    "stock": (cmd_stock, False),
    "list": (cmd_list, False),
}


def main(argv: list[str]) -> int:
    if not argv or argv[0] not in COMMANDS:
        print(f"usage: inv.py {{{'|'.join(COMMANDS)}}} ...", file=sys.stderr)
        return 1
    handler, changes = COMMANDS[argv[0]]
    try:
        path = state_path()
        state = load_state(path)
        lines = handler(state, argv[1:])
        if changes:
            save_state(path, state)
    except InvError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    for line in lines:
        print(line)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
