"""The printed text of a collection letter, for the mail merge.

The letter starts with the facility name, the day it was written and the tenant's name, then
one paragraph that depends on its kind, then the invoice's balance on the day it is printed.
"""
from __future__ import annotations

from lockbay.core.errors import NotFound
from lockbay.core.money import fmt
from lockbay.db import ops_repo, tenants_repo
from lockbay.db.connection import one
from lockbay.services import facility, invoices

PARAGRAPHS = {
    "late notice": "Your invoice {invoice} is past due. Please pay it to avoid a late fee.",
    "overlock notice": "Your invoice {invoice} is more than 30 days past due. Your unit has been overlocked "
                       "and gate access is suspended until the account is brought current.",
    "lien notice": "Your invoice {invoice} is more than 60 days past due. The contents of your unit may be "
                   "sold at a lien auction unless the account is paid in full.",
}


def render(conn, letter_id: int) -> list[str]:
    row = one(conn, "SELECT * FROM letters WHERE id = ?", (letter_id,))
    if row is None:
        raise NotFound(f"no letter {letter_id}")
    tenant = tenants_repo.get(conn, row["tenant_id"])
    invoice = invoices.get(conn, row["invoice_id"])
    name = facility.show(conn)[0].split(" | ", 1)[1]
    phone = ops_repo.setting(conn, "facility_phone", "-")
    return [
        name,
        row["day"],
        f"Dear {tenant['name']},",
        PARAGRAPHS[row["kind"]].format(invoice=invoice["id"]),
        f"Balance due: {fmt(invoices.balance(conn, invoice))}",
        f"Questions? Call us at {phone}.",
    ]
