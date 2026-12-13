"""What a visit costs and how much of it the patient pays."""
from clinicq import money

VISIT_FEES = {1: 14750, 2: 11750, 3: 8000}
PLUS_COPAY = 1500


def visit_fee(appt: dict) -> int:
    fee = VISIT_FEES[appt["triage"]]
    return fee


def copay(plan: str, fee: int, appt: dict) -> int:
    if plan == "basic":
        return money.percent(fee, 15)
    if plan == "plus":
        return min(PLUS_COPAY, fee)
    return fee
