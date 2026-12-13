"""Bank deposits of cash and checks.

`deposit --on DAY` puts every cash and check payment received on or before DAY that is not yet
in a deposit into a new deposit. Card payments are settled by the card processor and never
deposited. A payment is deposited once. With nothing to deposit, nothing is created.
"""
from __future__ import annotations

from lockbay.core import dates
from lockbay.core.errors import NotFound
from lockbay.core.money import fmt
from lockbay.db import deposits_repo
from lockbay.services import audit


def make(conn, day_text: str) -> list[str]:
    day = dates.parse_day(day_text).isoformat()
    rows = deposits_repo.undeposited(conn, day)
    if not rows:
        return ["nothing to deposit"]
    cash = sum(row["amount_cents"] for row in rows if row["method"] == "cash")
    check = sum(row["amount_cents"] for row in rows if row["method"] == "check")
    deposit_id = deposits_repo.insert(conn, day, cash, check)
    for row in rows:
        deposits_repo.add_item(conn, deposit_id, row["id"])
    audit.record(conn, day, "deposit", f"{deposit_id} {fmt(cash + check)}")
    return [f"deposit {deposit_id}: cash {fmt(cash)}, checks {fmt(check)}, total {fmt(cash + check)}"]


def listing(conn) -> list[str]:
    rows = deposits_repo.listing(conn)
    if not rows:
        return ["no deposits"]
    return [f"{row['id']} | {row['day']} | {fmt(row['cash_cents'])} | {fmt(row['check_cents'])} | "
            f"{fmt(row['cash_cents'] + row['check_cents'])}" for row in rows]


def show(conn, deposit_id: int) -> list[str]:
    row = deposits_repo.get(conn, deposit_id)
    if row is None:
        raise NotFound(f"no deposit {deposit_id}")
    lines = [f"deposit {row['id']} on {row['day']}"]
    for item in deposits_repo.items(conn, deposit_id):
        lines.append(f"payment {item['id']} | {item['received_on']} | {item['tenant_id']} | {item['method']} | "
                     f"{fmt(item['amount_cents'])}")
    lines.append(f"total {fmt(row['cash_cents'] + row['check_cents'])}")
    return lines
