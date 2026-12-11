"""What a visit costs and how much of it the patient pays."""
from clinicq import money

VISIT_FEES = {1: 14750, 2: 11750, 3: 8000}
PLUS_COPAY = 1500
LONG_EXTRA = 4000
BASIC_RISE_DAY = "2026-07-01"


def visit_fee(appt: dict) -> int:
    fee = VISIT_FEES[appt["triage"]]
    if appt.get("minutes", 15) == 30:
        fee += LONG_EXTRA
    return fee


def copay(plan: str, fee: int, appt: dict) -> int:
    if plan == "basic":
        return money.percent(fee, 20 if appt["day"] >= BASIC_RISE_DAY else 15)
    if plan == "plus":
        if appt["triage"] == 1:
            return 0
        return min(PLUS_COPAY, fee)
    return fee
