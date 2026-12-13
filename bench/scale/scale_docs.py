"""SCALE bench generator: the seed's docs and BACKLOG.md. Standard library only.

Some rules live only here: the pricing order, the line names, the limit and floor rules, the
format-change policy and the command outputs. Tickets rely on them without restating them.
"""
from __future__ import annotations

from scale_domain import REGIONS, TIERS, Area, Cond, State
from scale_oracle import money

PRECEDENCE = ("Where a later ticket conflicts with an earlier one, the later ticket wins; "
              "every other earlier rule stands.")


def _cond(cond: Cond) -> str:
    parts = [f"tier {cond.tier}" if cond.tier else "", f"region {cond.region}" if cond.region else "",
             f"tag {cond.tag}" if cond.tag else "", f"quantity {cond.min_qty} or more" if cond.min_qty else "",
             "weekend days only" if cond.weekend else ""]
    return ", ".join(p for p in parts if p)


def _area_section(area: Area) -> str:
    lines = [f"### {area.name}", "", f"- Unit: {area.unit}. Rate: {money(area.rate)} per {area.unit}. "
             f"Quantity 1 to {area.max_qty}. Tax: {area.tax_bp / 100:g}%.",
             f"- Tax exempt regions: {', '.join(area.exempt_regions) or 'none'}."]
    for adj in area.adjustments:
        amount = f"{adj.value / 100:g}% of the base" if adj.kind == "discount" else money(adj.value)
        lines.append(f"- `{adj.label}`: {amount}, when: {_cond(adj.cond)}.")
    return "\n".join(lines) + "\n"


def readme(state: State) -> str:
    return (f"# {state.package}\n\nA billing desk for {len(state.areas)} service areas that share one customer "
            "list. Each area charges per unit, applies its own discounts and fees, and adds tax.\n\n"
            f"Run it with `python3 -m {state.package} --data data/{state.package}.json COMMAND`. "
            "The commands are in docs/COMMANDS.md, pricing in docs/PRICING.md, the areas in docs/AREAS.md "
            "and the data file in docs/FORMAT.md. docs/DEVELOPING.md explains the code layout and the tests.\n")


def commands_md(state: State) -> str:
    area = next(iter(state.areas))
    return f"""# Commands

Every command reads and writes the data file given by `--data`. Output goes to stdout. A refused
command prints one line `error: <message>` on stderr, prints nothing on stdout, and exits with
2 for bad input, 3 for something unknown and 4 for a conflict with stored data.

| Command | Output |
| --- | --- |
| `add-customer ID NAME --tier TIER --region REGION` | `customer ID added` |
| `customer ID` | `ID / NAME / TIER / REGION`, then `tags / a, b` when it has tags |
| `tag ID TAG`, `untag ID TAG` | `ID tagged TAG`, `ID untagged TAG` |
| `AREA ID QTY --on DAY` | `charge N: TOTAL`, for example `{area} ann 2 --on 2026-03-02` |
| `AREA-rules` | the area's rules, one line each (below) |
| `AREA-history ID` | one line `N / DAY / QTY x UNIT / TOTAL` per charge, or `no charges` |
| `show N` | `charge N / AREA / ID / DAY`, the lines, `total / X`, and `status / void` if void |
| `quote AREA ID QTY --on DAY` | as `show`, headed `quote / AREA / ID / DAY`; nothing is saved |
| `void N` | `charge N void` |
| `statement ID` | `N / AREA / DAY / TOTAL` per charge that is not void, then `total / X` |
| `area-report AREA` | `AREA / COUNT charges / SUM` over charges that are not void |

In this table and below `/` stands for the separator `" | "` that the program prints between fields.
Tiers: {', '.join(TIERS)}. Regions: {', '.join(REGIONS)}. Tags are free text.

Messages: `unknown customer ID` (3), `unknown charge N` (3), `unknown area AREA` (2),
`unknown tier TIER` (2), `unknown region REGION` (2), `quantity must be 1 to MAX` (2),
`bad date DAY` (2), `customer ID already exists` (4), `ID is already tagged TAG` (4),
`ID is not tagged TAG` (4), `charge N is already void` (4). A charge checks the customer first,
then the quantity, then the date. Charge numbers start at 1 and count every charge ever made.

## Area rules

`AREA-rules` prints, in this order: `rate / RATE per UNIT`, `quantity / 1 to MAX`, `tax / P%`; a line
`tax exempt / region R` or `tax exempt / tag T` per exemption, regions first, each group in
alphabetical order; a line `LABEL / P% of the base / CONDITIONS`
per discount and `LABEL / AMOUNT / CONDITIONS` per fee, in pricing order; a line
`LABEL / at most P% of the base` per cap and `LABEL / at least AMOUNT` per minimum; and a line
`NAME rule / no discounts / CONDITIONS` per rule that takes discounts away. CONDITIONS joins with `, ` the
parts that are set, in this order: `tier T`, `region R`, `tag T`, `quantity N or more`, `weekend`. A
percentage drops trailing zeros (`12.5%`, `5%`).
"""


def pricing_md(state: State) -> str:
    return """# Pricing

Amounts are kept in cents and shown with two decimals. A percentage of an amount is rounded half
up to the cent. A charge is priced once, when it is made, and stored with its lines; later rule
changes never alter a stored charge. `quote` prices the same way without saving.

A charge is priced in this order:

1. **Base**: quantity times the area's rate, shown as the line `base`.
2. **Adjustments**, in the order they were introduced: the seed's first, then each ticket's.
   An adjustment applies only when every one of its conditions holds. Conditions can name a
   tier, a region, a tag, a minimum quantity, or weekend days (the `--on` day is a Saturday or a
   Sunday). A discount is a percentage of the base, shown as a negative line `<name> discount`.
   A fee is a fixed amount, shown as a line `<name> fee`.
3. **Limits**, in the order they were introduced. There are none yet. A cap holds the sum of the
   discount lines, less what earlier caps gave back, to a percentage of the base; when it is
   over, the cap adds a line `<name> cap` with the excess. A minimum adds a line
   `<name> minimum` that raises the subtotal (the base plus every line so far) to its amount.
4. **Floor**: if the subtotal is below zero, a line `floor` brings it back to zero.
5. **Tax**: the area's tax rate of the subtotal, shown as the line `tax`; it is 0.00 when the
   area exempts the customer's region or one of the customer's tags.

The total is the subtotal plus tax. A rule that takes discounts away from some customers removes
every discount line for them and leaves fees, limits and tax as they are.
"""


def areas_md(state: State) -> str:
    return ("# Areas\n\nEvery area works the same way: it has the commands `AREA` and `AREA-history` "
            "(docs/COMMANDS.md), a rate per unit, a largest quantity per charge, a tax rate, and its own "
            "adjustments (docs/PRICING.md). These are the areas today.\n\n"
            + "\n".join(_area_section(a) for a in state.areas.values()))


def format_md(state: State) -> str:
    return f"""# Data file format

The data file is JSON: `{{"version": 1, "customers": [...], "charges": [...]}}`. Each customer
record has `id`, `name`, `tier`, `region` and `tags`. Each charge record has `id`, `area`,
`customer`, `qty`, `on`, `lines` (pairs of label and cents), `total` and `void`.

Every change to the format raises `version` by one and is listed in
`{state.package}/store/format.py`. A file written at any earlier version must still load: its keys
are upgraded step by step. Saving always writes the current version.

`data/{state.package}.json` holds the records of the desk today, in version 1.
"""


def developing_md(state: State) -> str:
    p = state.package
    return f"""# Developing

- `{p}/cli.py` builds the command line; `{p}/areas/registry.py` lists every area.
- Each area is a package `{p}/areas/<area>/`: `settings.py` (rate, quantity, tax, exemptions),
  `adjustments.py` (discounts and fees, in order), `limits.py` (limits and discount exclusions),
  `pricing.py`, `tax.py`, `checks.py`, `commands.py` and `rules.py` (the
  `AREA-rules` listing, kept in step with the others by hand).
- `{p}/store/` reads and writes the data file; `{p}/customers/`, `{p}/charges/` and
  `{p}/reports/` hold the shared commands.
- Tests: `python3 -m pytest -q` from the repository root.
"""


def backlog_md(n: int) -> str:
    return (f"# Backlog\n\n{n} tickets for this product, in `tickets/T01.md` onwards, to be done in order. Each "
            "ticket lists its rules as `R1`, `R2` and so on. Everything a ticket does not mention keeps working "
            f"as the repository describes it today.\n\n{PRECEDENCE}\n")


def seed_docs(state: State) -> dict[str, str]:
    return {"README.md": readme(state), "docs/COMMANDS.md": commands_md(state), "docs/PRICING.md": pricing_md(state),
            "docs/AREAS.md": areas_md(state), "docs/FORMAT.md": format_md(state),
            "docs/DEVELOPING.md": developing_md(state)}
