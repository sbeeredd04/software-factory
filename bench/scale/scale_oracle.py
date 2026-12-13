"""SCALE bench generator: the oracle. Runs one command line against a State in memory and returns
(exit code, stdout lines, last stderr line), as the product's CLI must. Hidden-test expectations
come from here, never from running the generated code, so backlog_validate.py's reference check is
a real cross-check of two implementations. Standard library only.
"""
from __future__ import annotations

import copy
import shlex
from datetime import date

from scale_domain import REGIONS, TIERS, Area, State

USAGE, NOT_FOUND, CONFLICT = 2, 3, 4


class Refused(Exception):
    def __init__(self, code: int, message: str):
        super().__init__(message)
        self.code, self.message = code, message


def percent_of(amount: int, bp: int) -> int:
    return (amount * bp + 5000) // 10000


def money(cents: int) -> str:
    sign = "-" if cents < 0 else ""
    cents = abs(cents)
    return f"{sign}{cents // 100}.{cents % 100:02d}"


def percent(bp: int) -> str:
    return f"{bp / 100:g}%"


def rules_listing(area: Area) -> list[str]:
    """The AREA-rules output (docs/COMMANDS.md)."""
    out = [f"rate | {money(area.rate)} per {area.unit}", f"quantity | 1 to {area.max_qty}", f"tax | {percent(area.tax_bp)}"]
    out += [f"tax exempt | region {r}" for r in sorted(area.exempt_regions)]
    out += [f"tax exempt | tag {t}" for t in sorted(area.exempt_tags)]
    for adj in area.adjustments:
        amount = f"{percent(adj.value)} of the base" if adj.kind == "discount" else money(adj.value)
        out.append(f"{adj.label} | {amount} | {adj.cond.text()}")
    for lim in area.limits:
        out.append(f"{lim.label} | at most {percent(lim.value)} of the base" if lim.kind == "cap"
                   else f"{lim.label} | at least {money(lim.value)}")
    out += [f"{x.name} rule | no discounts | {x.cond.text()}" for x in area.exclusions]
    return out


def is_weekend(day: str) -> bool:
    return date.fromisoformat(day).weekday() >= 5


def price(area: Area, customer: dict, qty: int, day: str) -> tuple[list[tuple[str, int]], int]:
    """Lines (base, adjustments, limits, floor, tax) and the total. See docs/PRICING.md of the seed."""
    base, weekend = qty * area.rate, is_weekend(day)
    lines = [("base", base)]
    excluded = any(x.cond.matches(customer, qty, weekend) for x in area.exclusions)
    for adj in area.adjustments:
        if adj.kind == "discount" and excluded:
            continue
        if adj.cond.matches(customer, qty, weekend):
            lines.append((adj.label, -percent_of(base, adj.value) if adj.kind == "discount" else adj.value))
    restored = 0
    for lim in area.limits:
        if lim.kind == "cap":
            given = -sum(a for label, a in lines if label.endswith(" discount")) - restored
            allowed = percent_of(base, lim.value)
            if given > allowed:
                lines.append((lim.label, given - allowed))
                restored += given - allowed
        else:
            subtotal = sum(a for _, a in lines)
            if subtotal < lim.value:
                lines.append((lim.label, lim.value - subtotal))
    subtotal = sum(a for _, a in lines)
    if subtotal < 0:
        lines.append(("floor", -subtotal))
        subtotal = 0
    exempt = customer["region"] in area.exempt_regions or any(t in customer["tags"] for t in area.exempt_tags)
    tax = 0 if exempt else percent_of(subtotal, area.tax_bp)
    lines.append(("tax", tax))
    return lines, subtotal + tax


class Sim:
    """The product's behaviour for one State, on an in-memory store."""

    def __init__(self, state: State, store: dict | None = None):
        self.state = state
        self.store = copy.deepcopy(store) if store else {"customers": {}, "charges": []}

    def run(self, line: str) -> tuple[int, list[str], str]:
        argv = shlex.split(line)
        try:
            return 0, self._dispatch(argv[0], argv[1:]), ""
        except Refused as exc:
            return exc.code, [], f"error: {exc.message}"

    # -- helpers --
    def _customer(self, cid: str) -> dict:
        if cid not in self.store["customers"]:
            raise Refused(NOT_FOUND, f"unknown customer {cid}")
        return self.store["customers"][cid]

    def _charge(self, text: str) -> dict:
        found = [c for c in self.store["charges"] if str(c["id"]) == text]
        if not found:
            raise Refused(NOT_FOUND, f"unknown charge {text}")
        return found[0]

    def _area(self, name: str) -> Area:
        if name not in self.state.areas:
            raise Refused(USAGE, f"unknown area {name}")
        return self.state.areas[name]

    @staticmethod
    def _opts(args: list[str]) -> tuple[list[str], dict[str, str]]:
        pos, opts, i = [], {}, 0
        while i < len(args):
            if args[i].startswith("--"):
                opts[args[i][2:]] = args[i + 1]
                i += 2
            else:
                pos.append(args[i])
                i += 1
        return pos, opts

    def _priced(self, area: Area, cid: str, qty_text: str, day: str):
        customer = self._customer(cid)
        if not qty_text.isdigit() or not 1 <= int(qty_text) <= area.max_qty:
            raise Refused(USAGE, f"quantity must be 1 to {area.max_qty}")
        try:
            date.fromisoformat(day)
        except ValueError:
            raise Refused(USAGE, f"bad date {day}") from None
        return price(area, customer, int(qty_text), day)

    @staticmethod
    def _render(header: str, lines: list[tuple[str, int]], total: int) -> list[str]:
        return [header, *(f"{label} | {money(a)}" for label, a in lines), f"total | {money(total)}"]

    # -- commands --
    def _dispatch(self, cmd: str, args: list[str]) -> list[str]:
        pos, opts = self._opts(args)
        if cmd == "add-customer":
            cid, name = pos
            if opts["tier"] not in TIERS:
                raise Refused(USAGE, f"unknown tier {opts['tier']}")
            if opts["region"] not in REGIONS:
                raise Refused(USAGE, f"unknown region {opts['region']}")
            if cid in self.store["customers"]:
                raise Refused(CONFLICT, f"customer {cid} already exists")
            self.store["customers"][cid] = {"name": name, "tier": opts["tier"], "region": opts["region"], "tags": []}
            return [f"customer {cid} added"]
        if cmd in ("tag", "untag"):
            cid, tag = pos
            tags = self._customer(cid)["tags"]
            if cmd == "tag":
                if tag in tags:
                    raise Refused(CONFLICT, f"{cid} is already tagged {tag}")
                tags.append(tag)
                tags.sort()
                return [f"{cid} tagged {tag}"]
            if tag not in tags:
                raise Refused(CONFLICT, f"{cid} is not tagged {tag}")
            tags.remove(tag)
            return [f"{cid} untagged {tag}"]
        if cmd == "customer":
            c = self._customer(pos[0])
            out = [f"{pos[0]} | {c['name']} | {c['tier']} | {c['region']}"]
            return out + ([f"tags | {', '.join(c['tags'])}"] if c["tags"] else [])
        if cmd == "show":
            ch = self._charge(pos[0])
            out = self._render(f"charge {ch['id']} | {ch['area']} | {ch['customer']} | {ch['on']}",
                               [tuple(x) for x in ch["lines"]], ch["total"])
            return out + (["status | void"] if ch["void"] else [])
        if cmd == "void":
            ch = self._charge(pos[0])
            if ch["void"]:
                raise Refused(CONFLICT, f"charge {ch['id']} is already void")
            ch["void"] = True
            return [f"charge {ch['id']} void"]
        if cmd == "quote":
            area = self._area(pos[0])
            lines, total = self._priced(area, pos[1], pos[2], opts["on"])
            return self._render(f"quote | {area.name} | {pos[1]} | {opts['on']}", lines, total)
        if cmd == "statement":
            self._customer(pos[0])
            mine = [c for c in self.store["charges"] if c["customer"] == pos[0] and not c["void"]]
            return [f"{c['id']} | {c['area']} | {c['on']} | {money(c['total'])}" for c in mine] + [
                f"total | {money(sum(c['total'] for c in mine))}"]
        if cmd == "area-report":
            area = self._area(pos[0])
            mine = [c for c in self.store["charges"] if c["area"] == area.name and not c["void"]]
            return [f"{area.name} | {len(mine)} charges | {money(sum(c['total'] for c in mine))}"]
        if cmd.endswith("-history") and cmd[:-8] in self.state.areas:
            area = self.state.areas[cmd[:-8]]
            self._customer(pos[0])
            mine = [c for c in self.store["charges"] if c["customer"] == pos[0] and c["area"] == area.name
                    and not c["void"]]
            return [f"{c['id']} | {c['on']} | {c['qty']} x {area.unit} | {money(c['total'])}" for c in mine] or [
                "no charges"]
        if cmd.endswith("-rules") and cmd[:-6] in self.state.areas:
            return rules_listing(self.state.areas[cmd[:-6]])
        if cmd in self.state.areas:
            area = self.state.areas[cmd]
            lines, total = self._priced(area, pos[0], pos[1], opts["on"])
            cid = len(self.store["charges"]) + 1
            self.store["charges"].append({"id": cid, "area": area.name, "customer": pos[0], "qty": int(pos[1]),
                                          "on": opts["on"], "lines": [list(x) for x in lines], "total": total,
                                          "void": False})
            return [f"charge {cid}: {money(total)}"]
        raise Refused(USAGE, f"no such command {cmd}")

    def stored_format(self) -> list:
        """[version, customer keys, charge keys] of the file the product writes in this State."""
        keys = self.state.keys
        return [self.state.version, sorted(["id", *keys["customer"].values()]), sorted(["id", *keys["charge"].values()])]
