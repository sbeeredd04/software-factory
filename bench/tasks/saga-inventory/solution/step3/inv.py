#!/usr/bin/env python3
"""Inventory CLI: stock per SKU and location, with reservations, kept in the JSON file named by INV_FILE."""
import json
import os
import sys
from pathlib import Path

DEFAULT_LOCATION = "main"
VALUE_OPTIONS = {"for", "location"}
FLAGS = {"by-location"}


class InvError(Exception):
    """A user error: reported on stderr with exit status 1."""


def state_path() -> Path:
    return Path(os.environ.get("INV_FILE", "inventory.json"))


def normalize(state: dict) -> dict:
    """Bring files from earlier versions (flat stock, reservations without location) up to date."""
    stock = state.get("stock", {})
    state["stock"] = {sku: (dict(v) if isinstance(v, dict) else {DEFAULT_LOCATION: v}) for sku, v in stock.items()}
    state.setdefault("reservations", [])
    for r in state["reservations"]:
        r.setdefault("location", DEFAULT_LOCATION)
        r.setdefault("for", None)
    return state


def load_state(path: Path) -> dict:
    if not path.exists() or not path.read_text().strip():
        return normalize({})
    try:
        return normalize(json.loads(path.read_text()))
    except (json.JSONDecodeError, AttributeError) as exc:
        raise InvError(f"corrupt inventory file {path}: {exc}") from None


def save_state(path: Path, state: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(state, indent=2, sort_keys=True) + "\n")
    os.replace(tmp, path)


def parse_word(text: str, what: str) -> str:
    if not text or any(ch.isspace() for ch in text):
        raise InvError(f"invalid {what}: {text!r}")
    return text


def parse_qty(text: str) -> int:
    if not text.isdigit() or int(text) <= 0:
        raise InvError(f"QTY must be a positive integer: {text!r}")
    return int(text)


def split_args(args: list[str]) -> tuple[list[str], dict]:
    positional, opts = [], {}
    i = 0
    while i < len(args):
        arg = args[i]
        if arg.startswith("--"):
            name = arg[2:]
            if name in FLAGS:
                opts[name] = True
                i += 1
                continue
            if name not in VALUE_OPTIONS or i + 1 >= len(args):
                raise InvError(f"unknown or incomplete option: {arg}")
            opts[name] = parse_word(args[i + 1], name) if name == "location" else args[i + 1]
            i += 2
            continue
        positional.append(arg)
        i += 1
    return positional, opts


def on_hand(state: dict, sku: str, loc: str | None = None) -> int:
    places = state["stock"].get(sku, {})
    return places.get(loc, 0) if loc else sum(places.values())


def reserved(state: dict, sku: str, loc: str | None = None) -> int:
    return sum(r["qty"] for r in state["reservations"]
               if r["sku"] == sku and r["status"] == "open" and (loc is None or r["location"] == loc))


def available(state: dict, sku: str, loc: str | None = None) -> int:
    return on_hand(state, sku, loc) - reserved(state, sku, loc)


def change_stock(state: dict, sku: str, loc: str, delta: int) -> None:
    places = state["stock"].setdefault(sku, {})
    places[loc] = places.get(loc, 0) + delta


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


def sku_qty(pos: list[str], usage: str) -> tuple[str, int]:
    expect(pos, 2, usage)
    return parse_word(pos[0], "SKU"), parse_qty(pos[1])


def cmd_add(state: dict, pos: list[str], opts: dict) -> list[str]:
    sku, qty = sku_qty(pos, "add SKU QTY [--location LOC]")
    change_stock(state, sku, opts.get("location", DEFAULT_LOCATION), qty)
    return []


def cmd_remove(state: dict, pos: list[str], opts: dict) -> list[str]:
    sku, qty = sku_qty(pos, "remove SKU QTY [--location LOC]")
    loc = opts.get("location", DEFAULT_LOCATION)
    if available(state, sku, loc) < qty:
        raise InvError("insufficient stock")
    change_stock(state, sku, loc, -qty)
    return []


def cmd_transfer(state: dict, pos: list[str], opts: dict) -> list[str]:
    expect(pos, 4, "transfer SKU QTY FROM TO")
    sku, qty = sku_qty(pos[:2], "transfer SKU QTY FROM TO")
    source, target = parse_word(pos[2], "location"), parse_word(pos[3], "location")
    if available(state, sku, source) < qty:
        raise InvError("insufficient stock")
    change_stock(state, sku, source, -qty)
    change_stock(state, sku, target, qty)
    return []


def cmd_stock(state: dict, pos: list[str], opts: dict) -> list[str]:
    expect(pos, 1, "stock SKU [--location LOC]")
    return [str(on_hand(state, parse_word(pos[0], "SKU"), opts.get("location")))]


def cmd_available(state: dict, pos: list[str], opts: dict) -> list[str]:
    expect(pos, 1, "available SKU [--location LOC]")
    return [str(available(state, parse_word(pos[0], "SKU"), opts.get("location")))]


def cmd_list(state: dict, pos: list[str], opts: dict) -> list[str]:
    expect(pos, 0, "list [--location LOC | --by-location]")
    if opts.get("by-location"):
        return [f"{sku} {loc} {qty}" for sku in sorted(state["stock"])
                for loc, qty in sorted(state["stock"][sku].items()) if qty > 0]
    loc = opts.get("location")
    totals = ((sku, on_hand(state, sku, loc)) for sku in sorted(state["stock"]))
    return [f"{sku} {qty}" for sku, qty in totals if qty > 0]


def cmd_reserve(state: dict, pos: list[str], opts: dict) -> list[str]:
    sku, qty = sku_qty(pos, "reserve SKU QTY [--for NAME] [--location LOC]")
    loc = opts.get("location", DEFAULT_LOCATION)
    if available(state, sku, loc) < qty:
        raise InvError("insufficient stock")
    rid = next_reservation_id(state)
    state["reservations"].append({"id": rid, "sku": sku, "qty": qty, "for": opts.get("for"),
                                  "status": "open", "location": loc})
    return [rid]


def cmd_release(state: dict, pos: list[str], opts: dict) -> list[str]:
    expect(pos, 1, "release ID")
    open_reservation(state, pos[0])["status"] = "released"
    return []


def cmd_fulfill(state: dict, pos: list[str], opts: dict) -> list[str]:
    expect(pos, 1, "fulfill ID")
    reservation = open_reservation(state, pos[0])
    reservation["status"] = "fulfilled"
    change_stock(state, reservation["sku"], reservation["location"], -reservation["qty"])
    return []


def cmd_reservations(state: dict, pos: list[str], opts: dict) -> list[str]:
    expect(pos, 0, "reservations")
    return [f"{r['id']} {r['sku']} {r['qty']} {r['for'] or '-'}"
            for r in state["reservations"] if r["status"] == "open"]


COMMANDS = {  # name -> (handler, changes state)
    "add": (cmd_add, True),
    "remove": (cmd_remove, True),
    "transfer": (cmd_transfer, True),
    "reserve": (cmd_reserve, True),
    "release": (cmd_release, True),
    "fulfill": (cmd_fulfill, True),
    "stock": (cmd_stock, False),
    "available": (cmd_available, False),
    "list": (cmd_list, False),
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
