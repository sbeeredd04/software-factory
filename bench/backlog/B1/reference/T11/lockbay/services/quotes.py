"""Move-in quotes: what a move-in would cost, without renting anything.

`quote UNIT --on DAY [--plan PLAN] [--promo CODE]` prints the lines the move-in invoice would
have on DAY (see proration.py) and their total, then the monthly amount billed from the next
month on (rent plus protection plan; the promotion only applies to the move-in invoice).
The unit must be available. Nothing is written.
"""
from __future__ import annotations

from lockbay.core import dates
from lockbay.core.errors import Refused
from lockbay.core.money import fmt
from lockbay.services import insurance, promotions, proration, units


def quote(conn, unit_id: str, day_text: str, plan_text: str | None, promo_text: str | None) -> list[str]:
    unit = units.get(conn, unit_id)
    start = dates.parse_day(day_text)
    plan = insurance.parse_plan(plan_text)
    promo = promotions.valid(conn, promo_text, start.isoformat()) if promo_text else None
    if unit["status"] != units.AVAILABLE:
        raise Refused(f"unit {unit['id']} is not available")
    amounts = proration.first_invoice_amounts(start, unit["rate_cents"], insurance.monthly_price(plan),
                                              promo["percent"] if promo else None)
    lines = [f"quote for {unit['id']} from {start.isoformat()}"]
    lines.append(f"rent | {fmt(amounts['rent_cents'])}")
    if amounts["promo_cents"]:
        lines.append(f"promotion {promo['code']} | -{fmt(amounts['promo_cents'])}")
    if amounts["insurance_cents"]:
        lines.append(f"insurance {plan} | {fmt(amounts['insurance_cents'])}")
    lines.append(f"admin fee | {fmt(amounts['admin_fee_cents'])}")
    due_now = (amounts["rent_cents"] - amounts["promo_cents"] + amounts["insurance_cents"]
               + amounts["admin_fee_cents"])
    lines.append(f"due at move-in | {fmt(due_now)}")
    lines.append(f"then monthly | {fmt(unit['rate_cents'] + insurance.monthly_price(plan))}")
    return lines
