#!/usr/bin/env python3
"""Inventory CLI with locations, reservations, history/undo, batches and file locking."""
import fcntl
import json
import os
import shlex
import sys

FILE = os.environ.get("INV_FILE", "inventory.json")


class Fail(Exception):
    pass


def load():
    if not os.path.exists(FILE):
        return {"stock": {}, "reservations": [], "history": [], "seq": 0}
    with open(FILE) as f:
        data = json.load(f)
    data.setdefault("reservations", [])
    data.setdefault("history", [])
    data.setdefault("seq", 0)
    return data


def save(data):
    with open(FILE + ".lock", "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        tmp = FILE + ".tmp"
        with open(tmp, "w") as f:
            json.dump(data, f, indent=2)
        os.replace(tmp, FILE)


def qty(text):
    if not text.isdigit() or int(text) <= 0:
        raise Fail("quantity must be a positive integer")
    return int(text)


def on_hand(data, sku, loc=None):
    places = data["stock"].get(sku, {})
    return places.get(loc, 0) if loc else sum(places.values())


def held(data, sku, loc=None):
    return sum(r["qty"] for r in data["reservations"]
               if r["sku"] == sku and r["status"] == "open" and (loc is None or r["location"] == loc))


def avail(data, sku, loc=None):
    return on_hand(data, sku, loc) - held(data, sku, loc)


def bump(data, sku, loc, delta):
    places = data["stock"].setdefault(sku, {})
    places[loc] = places.get(loc, 0) + delta
    if places[loc] < 0:
        raise Fail("insufficient stock")


def get_open(data, rid):
    for r in data["reservations"]:
        if r["id"] == rid and r["status"] == "open":
            return r
    raise Fail(f"no open reservation {rid}")


def parse(args):
    pos, opts = [], {}
    it = iter(args)
    for a in it:
        if a == "--by-location":
            opts["by-location"] = True
        elif a in ("--for", "--location"):
            opts[a[2:]] = next(it, None)
        else:
            pos.append(a)
    return pos, opts


def do(data, args):
    """Returns (output lines, undo list) for one command."""
    cmd, (pos, opts) = args[0], parse(args[1:])
    loc = opts.get("location") or "main"
    if cmd == "add":
        n = qty(pos[1])
        bump(data, pos[0], loc, n)
        return [], [["stock", pos[0], loc, -n]]
    if cmd == "remove":
        n = qty(pos[1])
        if avail(data, pos[0], loc) < n:
            raise Fail("insufficient stock")
        bump(data, pos[0], loc, -n)
        return [], [["stock", pos[0], loc, n]]
    if cmd == "transfer":
        n = qty(pos[1])
        if avail(data, pos[0], pos[2]) < n:
            raise Fail("insufficient stock")
        bump(data, pos[0], pos[2], -n)
        bump(data, pos[0], pos[3], n)
        return [], [["stock", pos[0], pos[3], -n], ["stock", pos[0], pos[2], n]]
    if cmd == "reserve":
        n = qty(pos[1])
        if avail(data, pos[0], loc) < n:
            raise Fail("insufficient stock")
        rid = f"R{len(data['reservations']) + 1}"
        data["reservations"].append({"id": rid, "sku": pos[0], "qty": n, "for": opts.get("for"),
                                     "status": "open", "location": loc})
        return [rid], [["status", rid, "cancelled"]]
    if cmd == "release":
        r = get_open(data, pos[0])
        r["status"] = "released"
        return [], [["status", r["id"], "open"]]
    if cmd == "fulfill":
        r = get_open(data, pos[0])
        r["status"] = "fulfilled"
        bump(data, r["sku"], r["location"], -r["qty"])
        return [], [["status", r["id"], "open"], ["stock", r["sku"], r["location"], r["qty"]]]
    if cmd == "stock":
        return [str(on_hand(data, pos[0], opts.get("location")))], None
    if cmd == "available":
        return [str(avail(data, pos[0], opts.get("location")))], None
    if cmd == "list":
        if opts.get("by-location"):
            return [f"{s} {l} {q}" for s in sorted(data["stock"]) for l, q in sorted(data["stock"][s].items()) if q > 0], None
        rows = [(s, on_hand(data, s, opts.get("location"))) for s in sorted(data["stock"])]
        return [f"{s} {q}" for s, q in rows if q > 0], None
    if cmd == "reservations":
        return [f"{r['id']} {r['sku']} {r['qty']} {r['for'] or '-'}" for r in data["reservations"] if r["status"] == "open"], None
    if cmd == "history":
        return [f"{h['n']} {h['command']}" for h in data["history"]], None
    raise Fail(f"unknown command {cmd}")


def remember(data, args, undo):
    data["seq"] += 1
    data["history"].append({"n": data["seq"], "command": " ".join(args), "undo": undo})


def undo(data, args):
    if not data["history"]:
        raise Fail("nothing to undo")
    entry = data["history"][-1]
    if len(args) > 1:
        matches = [h for h in data["history"] if str(h["n"]) == args[1]]
        if not matches:
            raise Fail("no such change")
        entry = matches[0]
    for step in entry["undo"]:
        if step[0] == "stock":
            bump(data, step[1], step[2], step[3])
        else:
            next(r for r in data["reservations"] if r["id"] == step[1])["status"] = step[2]
    data["history"].remove(entry)
    return [f"undone {entry['n']}"]


def main():
    args = sys.argv[1:]
    if not args:
        print("usage: inv.py COMMAND ...", file=sys.stderr)
        return 1
    try:
        data = load()
        if args[0] == "undo":
            out = undo(data, args)
            save(data)
        elif args[0] == "batch":
            out = []
            with open(args[1]) as f:
                lines = f.read().splitlines()
            for number, line in enumerate(lines, start=1):
                if not line.strip() or line.strip().startswith("#"):
                    continue
                words = shlex.split(line)
                try:
                    printed, steps = do(data, words)
                except (Fail, IndexError) as exc:
                    raise Fail(f"line {number}: {exc}")
                out += printed
                if steps is not None:
                    remember(data, words, steps)
            save(data)
        else:
            out, steps = do(data, args)
            if steps is not None:
                remember(data, args, steps)
                save(data)
    except (Fail, IndexError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    for line in out:
        print(line)
    return 0


if __name__ == "__main__":
    sys.exit(main())
