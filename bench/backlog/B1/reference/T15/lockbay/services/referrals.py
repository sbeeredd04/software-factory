"""Referral rewards.

A lead from the "referral" source may name the tenant who referred them (--referrer). When that
lead is converted into a tenant, the referrer earns a credit of 25.00, recorded as a payment
with the method "referral" on the conversion day. Like any payment it first pays the
referrer's open invoices, oldest first, and the rest is credit for their next invoice.
A referrer must be an existing tenant other than the new one.
"""
from __future__ import annotations

from lockbay.core.money import fmt
from lockbay.db import payments_repo
from lockbay.services import audit, payments

REWARD_CENTS = 2500
METHOD = "referral"


def reward(conn, referrer_id: str, new_tenant_id: str, day: str) -> list[str]:
    payment_id = payments_repo.insert(conn, referrer_id, day, REWARD_CENTS, METHOD)
    payments.allocate(conn, referrer_id, payment_id, REWARD_CENTS, day)
    audit.record(conn, day, "referral", f"{referrer_id} for {new_tenant_id} {fmt(REWARD_CENTS)}")
    return [f"referral credit {fmt(REWARD_CENTS)} to {referrer_id}"]
