#!/usr/bin/env python3
"""Inventory CLI: stock per SKU and location, with reservations, kept in the JSON file named by INV_FILE."""
import copy
import fcntl
import json
import os
import shlex
import sys
from contextlib import contextmanager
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
    state.setdefault("history", [])
    state.setdefault("next_change", 1)
    return state


def load_state(path: Path) -> dict:
    if not path.exists() or not path.read_text().strip():
        return normalize({})
    try:
        return normalize(json.loads(path.read_text()))
    except (json.JSONDecodeError, AttributeError) as exc:
        raise InvError(f"corrupt inventory file {path}: {exc}") from None


@contextmanager
def locked(path: Path):
    """Serialise every command on one file through an exclusive lock on a sidecar lock file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path.with_name(path.name + ".lock"), "a") as handle:
        fcntl.flock(handle, fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(handle, fcntl.LOCK_UN)


def save_state(path: Path, state: dict) -> None:
    """Write a temp file, fsync it and rename it over the old one, so readers never see a partial file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f"{path.name}.{os.getpid()}.tmp")
    with open(tmp, "w") as handle:
        handle.write(json.dumps(state, indent=2, sort_keys=True) + "\n")
        handle.flush()
        os.fsync(handle.fileno())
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


def find_reservation(state: dict, rid: str) -> dict | None:
    return next((r for r in state["reservations"] if r["id"] == rid), None)


def apply_op(state: dict, op: dict, reverse: bool = False) -> None:
    """Primitive changes recorded in history: a stock delta or a reservation status move."""
    if op["op"] == "stock":
        change_stock(state, op["sku"], op["loc"], -op["delta"] if reverse else op["delta"])
        return
    old, new = (op["after"], op["before"]) if reverse else (op["before"], op["after"])
    reservation = find_reservation(state, op["id"])
    if reservation is None or reservation["status"] != old:
        raise InvError(f"reservation {op['id']} is no longer {old}")
    reservation["status"] = new


def check_stock(state: dict) -> None:
    spots = {(sku, loc) for sku, places in state["stock"].items() for loc in places}
    spots |= {(r["sku"], r["location"]) for r in state["reservations"] if r["status"] == "open"}
    for sku, loc in spots:
        if available(state, sku, loc) < 0:
            raise InvError("insufficient stock")


def apply_ops(state: dict, ops: list[dict], reverse: bool = False) -> list[dict]:
    for op in (reversed(ops) if reverse else ops):
        apply_op(state, op, reverse)
    check_stock(state)
    return ops


def stock_op(sku: str, loc: str, delta: int) -> dict:
    return {"op": "stock", "sku": sku, "loc": loc, "delta": delta}


def status_op(rid: str, before: str, after: str) -> dict:
    return {"op": "status", "id": rid, "before": before, "after": after}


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


def cmd_add(state: dict, pos: list[str], opts: dict) -> tuple[list[str], list[dict]]:
    sku, qty = sku_qty(pos, "add SKU QTY [--location LOC]")
    return [], apply_ops(state, [stock_op(sku, opts.get("location", DEFAULT_LOCATION), qty)])


def cmd_remove(state: dict, pos: list[str], opts: dict) -> tuple[list[str], list[dict]]:
    sku, qty = sku_qty(pos, "remove SKU QTY [--location LOC]")
    return [], apply_ops(state, [stock_op(sku, opts.get("location", DEFAULT_LOCATION), -qty)])


def cmd_transfer(state: dict, pos: list[str], opts: dict) -> tuple[list[str], list[dict]]:
    expect(pos, 4, "transfer SKU QTY FROM TO")
    sku, qty = sku_qty(pos[:2], "transfer SKU QTY FROM TO")
    source, target = parse_word(pos[2], "location"), parse_word(pos[3], "location")
    return [], apply_ops(state, [stock_op(sku, source, -qty), stock_op(sku, target, qty)])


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


def cmd_reserve(state: dict, pos: list[str], opts: dict) -> tuple[list[str], list[dict]]:
    sku, qty = sku_qty(pos, "reserve SKU QTY [--for NAME] [--location LOC]")
    rid = next_reservation_id(state)
    state["reservations"].append({"id": rid, "sku": sku, "qty": qty, "for": opts.get("for"),
                                  "status": "undone", "location": opts.get("location", DEFAULT_LOCATION)})
    return [rid], apply_ops(state, [status_op(rid, "undone", "open")])


def cmd_release(state: dict, pos: list[str], opts: dict) -> tuple[list[str], list[dict]]:
    expect(pos, 1, "release ID")
    return [], apply_ops(state, [status_op(open_reservation(state, pos[0])["id"], "open", "released")])


def cmd_fulfill(state: dict, pos: list[str], opts: dict) -> tuple[list[str], list[dict]]:
    expect(pos, 1, "fulfill ID")
    r = open_reservation(state, pos[0])
    return [], apply_ops(state, [status_op(r["id"], "open", "fulfilled"), stock_op(r["sku"], r["location"], -r["qty"])])


def cmd_reservations(state: dict, pos: list[str], opts: dict) -> list[str]:
    expect(pos, 0, "reservations")
    return [f"{r['id']} {r['sku']} {r['qty']} {r['for'] or '-'}"
            for r in state["reservations"] if r["status"] == "open"]


def cmd_history(state: dict, pos: list[str], opts: dict) -> list[str]:
    expect(pos, 0, "history")
    return [f"{h['n']} {h['command']}" for h in state["history"]]


def cmd_undo(state: dict, pos: list[str], opts: dict) -> list[str]:
    if len(pos) > 1 or (pos and not pos[0].isdigit()):
        raise InvError("usage: undo [N]")
    if not state["history"]:
        raise InvError("nothing to undo")
    wanted = int(pos[0]) if pos else state["history"][-1]["n"]
    entry = next((h for h in state["history"] if h["n"] == wanted), None)
    if entry is None:
        raise InvError(f"no change {wanted} in history")
    work = copy.deepcopy(state)
    try:
        apply_ops(work, entry["ops"], reverse=True)
    except InvError as exc:
        raise InvError(f"cannot undo {wanted}: {exc}") from None
    work["history"] = [h for h in work["history"] if h["n"] != wanted]
    state.clear()
    state.update(work)
    return [f"undone {wanted}"]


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
    "history": (cmd_history, False),
    "undo": (cmd_undo, True),
    "batch": (None, True),
}
RECORDED = {"add", "remove", "transfer", "reserve", "release", "fulfill"}


def record(state: dict, argv: list[str], ops: list[dict]) -> None:
    number = state["next_change"]
    state["history"].append({"n": number, "command": " ".join(argv), "ops": ops})
    state["next_change"] = number + 1


def execute(state: dict, argv: list[str]) -> tuple[list[str], list[dict]]:
    """Run one command against state; returns its output lines and the ops it recorded."""
    handler, _ = COMMANDS[argv[0]]
    pos, opts = split_args(argv[1:])
    result = handler(state, pos, opts)
    if argv[0] in RECORDED:
        return result
    return result, []


def cmd_batch(state: dict, argv: list[str]) -> list[str]:
    if len(argv) != 2:
        raise InvError("usage: batch FILE")
    try:
        text = Path(argv[1]).read_text()
    except OSError as exc:
        raise InvError(f"cannot read {argv[1]}: {exc}") from None
    work = copy.deepcopy(state)
    output, ops = [], []
    for number, raw in enumerate(text.splitlines(), start=1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        try:
            words = shlex.split(line)
            if words[0] not in COMMANDS or words[0] in ("batch", "undo"):
                raise InvError(f"unsupported command in batch: {words[0]}")
            lines, line_ops = execute(work, words)
        except (InvError, ValueError) as exc:
            raise InvError(f"line {number}: {exc}") from None
        output.extend(lines)
        ops.extend(line_ops)
    record(work, argv, ops)
    state.clear()
    state.update(work)
    return output


def run(argv: list[str]) -> list[str]:
    path = state_path()
    with locked(path):
        state = load_state(path)
        if argv[0] == "batch":
            lines = cmd_batch(state, argv)
        else:
            lines, ops = execute(state, argv)
            if argv[0] in RECORDED:
                record(state, argv, ops)
        if COMMANDS[argv[0]][1]:
            save_state(path, state)
    return lines


def main(argv: list[str]) -> int:
    if not argv or argv[0] not in COMMANDS:
        print(f"usage: inv.py {{{'|'.join(COMMANDS)}}} ...", file=sys.stderr)
        return 1
    try:
        lines = run(argv)
    except InvError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    for line in lines:
        print(line)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
