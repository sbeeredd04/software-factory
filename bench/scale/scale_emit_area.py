"""SCALE bench generator: the code of one service area for a State (seed and references alike).

Each area is its own package, written out in full, as in a codebase that grew one area at a time.
Standard library only.
"""
from __future__ import annotations

from scale_domain import Adj, Area, Cond, Limit


def _cond_code(cond: Cond) -> list[str]:
    out = []
    if cond.tier:
        out += [f'    if customer["tier"] != {cond.tier!r}:', "        return None"]
    if cond.region:
        out += [f'    if customer["region"] != {cond.region!r}:', "        return None"]
    if cond.tag:
        out += [f'    if {cond.tag!r} not in customer["tags"]:', "        return None"]
    if cond.min_qty:
        out += [f"    if qty < {cond.min_qty}:", "        return None"]
    if cond.weekend:
        out += ["    if not is_weekend(day):", "        return None"]
    return out


def _adjustment(adj: Adj) -> str:
    what = (f"{adj.value / 100:g}% of the base, as a negative line" if adj.kind == "discount"
            else f"a fixed {adj.value} cents")
    amount = (f"-percent_of(base, {adj.value})" if adj.kind == "discount" else str(adj.value))
    body = "\n".join([*_cond_code(adj.cond), f"    return {amount}"])
    return (f'\n\ndef {adj.name}_{adj.kind}(customer: dict, qty: int, day: str, base: int) -> int | None:\n'
            f'    """The {adj.label}: {what}; None when it does not apply."""\n{body}\n')


def adjustments_py(area: Area) -> str:
    funcs = "".join(_adjustment(a) for a in area.adjustments)
    order = "".join(f'    ("{a.label}", {a.name}_{a.kind}),\n' for a in area.adjustments)
    return (f'"""Adjustments for {area.name} charges: discounts and fees, each with its conditions."""\n'
            "from __future__ import annotations\n\n"
            "from __PKG__.core.dates import is_weekend\nfrom __PKG__.core.money import percent_of\n"
            "\n__all__ = [\"ORDER\", \"is_weekend\", \"percent_of\"]\n"
            f"{funcs}\n\n# Applied in this order (docs/PRICING.md).\nORDER = [\n{order}]\n")


def _limit(lim: Limit) -> str:
    if lim.kind == "cap":
        return (f"    # {lim.label}: discounts may take at most {lim.value / 100:g}% of the base.\n"
                f"    given = -sum(a for label, a in lines + added if label.endswith(\" discount\")) - restored\n"
                f"    allowed = percent_of(base, {lim.value})\n"
                f"    if given > allowed:\n"
                f"        added.append((\"{lim.label}\", given - allowed))\n"
                f"        restored += given - allowed\n")
    return (f"    # {lim.label}: the subtotal is raised to at least {lim.value} cents.\n"
            f"    subtotal = sum(a for _, a in lines + added)\n"
            f"    if subtotal < {lim.value}:\n"
            f"        added.append((\"{lim.label}\", {lim.value} - subtotal))\n")


def limits_py(area: Area) -> str:
    body = "".join(_limit(lim) for lim in area.limits) or "    # No limits yet.\n"
    excl = []
    for x in area.exclusions:
        excl.append(f"    # {x.name} rule")
        checks = []
        if x.cond.tier:
            checks.append(f'customer["tier"] == {x.cond.tier!r}')
        if x.cond.region:
            checks.append(f'customer["region"] == {x.cond.region!r}')
        if x.cond.tag:
            checks.append(f'{x.cond.tag!r} in customer["tags"]')
        excl += [f"    if {' and '.join(checks)}:", "        return True"]
    excl_body = "\n".join(excl) + "\n" if excl else ""
    return (f'"""Limits and discount exclusions for {area.name} charges (docs/PRICING.md)."""\n'
            "from __future__ import annotations\n\nfrom __PKG__.core.money import percent_of\n\n\n"
            "def no_discounts(customer: dict, qty: int, day: str) -> bool:\n"
            '    """True when this customer gets no discounts on this charge."""\n'
            f"{excl_body}    return False\n\n\n"
            "def apply(base: int, lines: list[tuple[str, int]]) -> list[tuple[str, int]]:\n"
            '    """The limit lines to add after the adjustments, in the order the limits were introduced."""\n'
            "    added: list[tuple[str, int]] = []\n    restored = 0\n"
            f"{body}    return added\n")


def settings_py(area: Area) -> str:
    return (f'"""Settings for the {area.name} area."""\n\nNAME = {area.name!r}\nUNIT = {area.unit!r}\n'
            f"# Price of one {area.unit}, in cents.\nRATE = {area.rate}\n"
            f"# A charge may be for 1 to MAX_QTY {area.unit}s.\nMAX_QTY = {area.max_qty}\n"
            f"# Tax in basis points (100 = 1%).\nTAX_BP = {area.tax_bp}\n"
            f"# Customers in these regions pay no tax on {area.name} charges.\n"
            f"EXEMPT_REGIONS = {sorted(area.exempt_regions)!r}\n"
            f"# Customers with any of these tags pay no tax on {area.name} charges.\n"
            f"EXEMPT_TAGS = {sorted(area.exempt_tags)!r}\n")


def tax_py(area: Area) -> str:
    return (f'"""Tax on {area.name} charges."""\nfrom __future__ import annotations\n\n'
            "from __PKG__.core.money import percent_of\n"
            f"from __PKG__.areas.{area.name} import settings\n\n\n"
            "def exempt(customer: dict) -> bool:\n"
            '    """True when the customer pays no tax in this area."""\n'
            '    if customer["region"] in settings.EXEMPT_REGIONS:\n        return True\n'
            '    return any(tag in settings.EXEMPT_TAGS for tag in customer["tags"])\n\n\n'
            "def tax_for(customer: dict, subtotal: int) -> int:\n"
            '    """Tax on a subtotal, rounded half up to the cent; zero when exempt."""\n'
            "    if exempt(customer):\n        return 0\n"
            "    return percent_of(subtotal, settings.TAX_BP)\n")


def pricing_py(area: Area) -> str:
    return (f'"""Pricing of one {area.name} charge (docs/PRICING.md)."""\nfrom __future__ import annotations\n\n'
            f"from __PKG__.areas.{area.name} import adjustments, limits, settings, tax\n\n\n"
            "def price(customer: dict, qty: int, day: str) -> tuple[list[tuple[str, int]], int]:\n"
            '    """The charge lines (base, adjustments, limits, floor, tax) and the total, in cents."""\n'
            "    base = qty * settings.RATE\n"
            '    lines: list[tuple[str, int]] = [("base", base)]\n'
            "    skip_discounts = limits.no_discounts(customer, qty, day)\n"
            "    for label, rule in adjustments.ORDER:\n"
            '        if skip_discounts and label.endswith(" discount"):\n            continue\n'
            "        amount = rule(customer, qty, day, base)\n"
            "        if amount is not None:\n            lines.append((label, amount))\n"
            "    lines += limits.apply(base, lines)\n"
            "    subtotal = sum(amount for _, amount in lines)\n"
            "    if subtotal < 0:\n"
            '        lines.append(("floor", -subtotal))\n        subtotal = 0\n'
            "    owed = tax.tax_for(customer, subtotal)\n"
            '    lines.append(("tax", owed))\n'
            "    return lines, subtotal + owed\n")


def checks_py(area: Area) -> str:
    return (f'"""Input checks for {area.name} charges."""\nfrom __future__ import annotations\n\n'
            "from __PKG__.core.errors import AppError, USAGE\n"
            f"from __PKG__.areas.{area.name} import settings\n\n\n"
            "def quantity(text: str) -> int:\n"
            '    """A whole number from 1 to MAX_QTY, else a usage error."""\n'
            "    if not text.isdigit() or not 1 <= int(text) <= settings.MAX_QTY:\n"
            '        raise AppError(USAGE, f"quantity must be 1 to {settings.MAX_QTY}")\n'
            "    return int(text)\n")


def commands_py(area: Area) -> str:
    n = area.name
    return (f'"""The {n} commands: charge a customer, and list their {n} charges."""\n'
            "from __future__ import annotations\n\n"
            f"from __PKG__.areas.{n} import checks, pricing, rules, settings\n"
            "from __PKG__.charges.model import add_charge\n"
            "from __PKG__.core.dates import parse_day\nfrom __PKG__.core.money import money\n"
            "from __PKG__.customers.model import find_customer\n\n\n"
            "def register(sub) -> None:\n"
            f'    charge = sub.add_parser("{n}", help="charge a customer for {n}, per {area.unit}")\n'
            '    charge.add_argument("customer")\n    charge.add_argument("qty")\n'
            '    charge.add_argument("--on", required=True, help="the day, YYYY-MM-DD")\n'
            "    charge.set_defaults(handler=run_charge)\n"
            f'    history = sub.add_parser("{n}-history", help="list a customer\'s {n} charges")\n'
            '    history.add_argument("customer")\n    history.set_defaults(handler=run_history)\n'
            f'    listing = sub.add_parser("{n}-rules", help="list what {n} charges")\n'
            "    listing.set_defaults(handler=run_rules)\n\n\n"
            "def quote(db: dict, customer_id: str, qty_text: str, day_text: str):\n"
            '    """Lines and total for a charge, without saving anything."""\n'
            "    customer = find_customer(db, customer_id)\n"
            "    qty = checks.quantity(qty_text)\n    day = parse_day(day_text)\n"
            "    return pricing.price(customer, qty, day)\n\n\n"
            "def run_charge(db: dict, args) -> tuple[list[str], bool]:\n"
            "    lines, total = quote(db, args.customer, args.qty, args.on)\n"
            "    charge = add_charge(db, settings.NAME, args.customer, int(args.qty), args.on, lines, total)\n"
            '    return [f"charge {charge[\'id\']}: {money(total)}"], True\n\n\n'
            "def run_history(db: dict, args) -> tuple[list[str], bool]:\n"
            "    find_customer(db, args.customer)\n"
            '    mine = [c for c in db["charges"] if c["customer"] == args.customer and c["area"] == settings.NAME\n'
            '            and not c["void"]]\n'
            '    out = [f"{c[\'id\']} | {c[\'on\']} | {c[\'qty\']} x {settings.UNIT} | {money(c[\'total\'])}" for c in mine]\n'
            '    return out or ["no charges"], False\n\n\n'
            "def run_rules(db: dict, args) -> tuple[list[str], bool]:\n"
            "    return rules.listing(), False\n")


def rules_py(area: Area) -> str:
    adjustments = "".join(f"    ({a.label!r}, {a.kind!r}, {a.value}, {a.cond.text()!r}),\n" for a in area.adjustments)
    limits = "".join(f"    ({x.label!r}, {x.kind!r}, {x.value}),\n" for x in area.limits)
    exclusions = "".join(f"    ({x.name + ' rule'!r}, {x.cond.text()!r}),\n" for x in area.exclusions)
    return (f'"""What the {area.name} area charges, as the {area.name}-rules command lists it (docs/COMMANDS.md).\n\n'
            'Keep this in step with settings.py, adjustments.py and limits.py."""\n'
            "from __future__ import annotations\n\n"
            f"from __PKG__.areas.{area.name} import settings\nfrom __PKG__.core.money import money\n\n"
            "# (label, kind, value, conditions), in the order they were introduced.\n"
            f"ADJUSTMENTS = [\n{adjustments}]\n"
            "# (label, kind, value): a cap in basis points of the base, a minimum in cents.\n"
            f"LIMITS = [\n{limits}]\n"
            "# (label, conditions): customers who get no discounts in this area.\n"
            f"EXCLUSIONS = [\n{exclusions}]\n\n\n"
            "def percent(basis_points: int) -> str:\n"
            '    return f"{basis_points / 100:g}%"\n\n\n'
            "def listing() -> list[str]:\n"
            '    """One line per rule: rate, quantity, tax, exemptions, adjustments, limits, exclusions."""\n'
            '    out = [f"rate | {money(settings.RATE)} per {settings.UNIT}", f"quantity | 1 to {settings.MAX_QTY}",\n'
            '           f"tax | {percent(settings.TAX_BP)}"]\n'
            '    out += [f"tax exempt | region {region}" for region in settings.EXEMPT_REGIONS]\n'
            '    out += [f"tax exempt | tag {tag}" for tag in settings.EXEMPT_TAGS]\n'
            "    for label, kind, value, conditions in ADJUSTMENTS:\n"
            '        amount = f"{percent(value)} of the base" if kind == "discount" else money(value)\n'
            '        out.append(f"{label} | {amount} | {conditions}")\n'
            "    for label, kind, value in LIMITS:\n"
            '        if kind == "cap":\n'
            '            out.append(f"{label} | at most {percent(value)} of the base")\n'
            "        else:\n"
            '            out.append(f"{label} | at least {money(value)}")\n'
            '    out += [f"{label} | no discounts | {conditions}" for label, conditions in EXCLUSIONS]\n'
            "    return out\n")


def area_files(area: Area) -> dict[str, str]:
    base = f"__PKG__/areas/{area.name}"
    return {
        f"{base}/__init__.py": f'"""The {area.name} area: charges per {area.unit}."""\n',
        f"{base}/settings.py": settings_py(area), f"{base}/adjustments.py": adjustments_py(area),
        f"{base}/limits.py": limits_py(area), f"{base}/tax.py": tax_py(area), f"{base}/pricing.py": pricing_py(area),
        f"{base}/checks.py": checks_py(area), f"{base}/commands.py": commands_py(area),
        f"{base}/rules.py": rules_py(area),
    }
