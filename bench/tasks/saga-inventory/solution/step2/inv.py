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
        return {"stock": {}, "reservations": []}
    try:
        state = json.loads(path.read_text())
    except json.JSONDecodeError as exc:
        raise InvError(f"corrupt inventory file {path}: {exc}") from None
    state.setdefault("stock", {})
    state.setdefault("reservations", [])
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


VALUE_OPTIONS = {"for"}


def split_args(args: list[str]) -> tuple[list[str], dict]:
    positional, opts = [], {}
    i = 0
    while i < len(args):
        arg = args[i]
        if arg.startswith("--"):
            name = arg[2:]
            if name not in VALUE_OPTIONS or i + 1 >= len(args):
                raise InvError(f"unknown or incomplete option: {arg}")
            opts[name] = args[i + 1]
            i += 2
            continue
        positional.append(arg)
        i += 1
    return positional, opts


def reserved(state: dict, sku: str) -> int:
    return sum(r["qty"] for r in state["reservations"] if r["sku"] == sku and r["status"] == "open")


def available(state: dict, sku: str) -> int:
    return state["stock"].get(sku, 0) - reserved(state, sku)


def open_reservation(state: dict, rid: str) -> dict:
    for r in state["reservations"]:
        if r["id"] == rid and r["status"] == "open":
            return r
    raise InvError(f"unknown or closed reservation: {rid}")


def next_reservation_id(state: dict) -> str:
    numbers = [int(r["id"][1:]) for r in state["reservations"] if r["id"][1:].isdigit()]
    return f"R{max(numbers, default=0) + 1}"


def expect(pos: list[str], count: int, usage: str) -> None:
    if len(pos) != count:
        raise InvError(f"usage: {usage}")


def cmd_add(state: dict, pos: list[str], opts: dict) -> list[str]:
    expect(pos, 2, "add SKU QTY")
    sku, qty = parse_sku(pos[0]), parse_qty(pos[1])
    state["stock"][sku] = state["stock"].get(sku, 0) + qty
    return []


def cmd_remove(state: dict, pos: list[str], opts: dict) -> list[str]:
    expect(pos, 2, "remove SKU QTY")
    sku, qty = parse_sku(pos[0]), parse_qty(pos[1])
    if available(state, sku) < qty:
        raise InvError("insufficient stock")
    state["stock"][sku] -= qty
    return []


def cmd_stock(state: dict, pos: list[str], opts: dict) -> list[str]:
    expect(pos, 1, "stock SKU")
    return [str(state["stock"].get(parse_sku(pos[0]), 0))]


def cmd_list(state: dict, pos: list[str], opts: dict) -> list[str]:
    expect(pos, 0, "list")
    return [f"{sku} {qty}" for sku, qty in sorted(state["stock"].items()) if qty > 0]


def cmd_available(state: dict, pos: list[str], opts: dict) -> list[str]:
    expect(pos, 1, "available SKU")
    return [str(available(state, parse_sku(pos[0])))]


def cmd_reserve(state: dict, pos: list[str], opts: dict) -> list[str]:
    expect(pos, 2, "reserve SKU QTY [--for NAME]")
    sku, qty = parse_sku(pos[0]), parse_qty(pos[1])
    if available(state, sku) < qty:
        raise InvError("insufficient stock")
    rid = next_reservation_id(state)
    state["reservations"].append({"id": rid, "sku": sku, "qty": qty, "for": opts.get("for"), "status": "open"})
    return [rid]


def cmd_release(state: dict, pos: list[str], opts: dict) -> list[str]:
    expect(pos, 1, "release ID")
    open_reservation(state, pos[0])["status"] = "released"
    return []


def cmd_fulfill(state: dict, pos: list[str], opts: dict) -> list[str]:
    expect(pos, 1, "fulfill ID")
    reservation = open_reservation(state, pos[0])
    reservation["status"] = "fulfilled"
    state["stock"][reservation["sku"]] -= reservation["qty"]
    return []


def cmd_reservations(state: dict, pos: list[str], opts: dict) -> list[str]:
    expect(pos, 0, "reservations")
    return [f"{r['id']} {r['sku']} {r['qty']} {r['for'] or '-'}"
            for r in state["reservations"] if r["status"] == "open"]


COMMANDS = {  # name -> (handler, changes state)
    "add": (cmd_add, True),
    "remove": (cmd_remove, True),
    "stock": (cmd_stock, False),
    "list": (cmd_list, False),
    "available": (cmd_available, False),
    "reserve": (cmd_reserve, True),
    "release": (cmd_release, True),
    "fulfill": (cmd_fulfill, True),
    "reservations": (cmd_reservations, False),
}


def main(argv: list[str]) -> int:
    if not argv or argv[0] not in COMMANDS:
        print(f"usage: inv.py {{{'|'.join(COMMANDS)}}} ...", file=sys.stderr)
        return 1
    handler, changes = COMMANDS[argv[0]]
    try:
        path = state_path()
        state = load_state(path)
        pos, opts = split_args(argv[1:])
        lines = handler(state, pos, opts)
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
