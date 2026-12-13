"""The rental agreement printed at move-in.

`agreement LEASE` prints the facility name, the lease number, the tenant and unit, the start
day, the monthly rent the lease started at, the protection plan, the gate code and the terms of
payment. The terms are written from the rules the program applies (due day, late fee, lockout),
so the printed agreement always says what billing really does.
"""
from __future__ import annotations

from lockbay.core.money import fmt
from lockbay.db import ops_repo, tenants_repo, units_repo
from lockbay.services import delinquency, facility, late_fees, leases


def terms() -> list[str]:
    return [
        "Rent is due on the 1st of each month.",
        f"A late fee of {late_fees.FEE_PERCENT}% of the month's rent, at least {fmt(late_fees.MIN_FEE_CENTS)}, "
        f"is charged when rent is more than {late_fees.GRACE_DAYS} days late.",
        f"Gate access is suspended when rent is more than {delinquency.OVERLOCK_AFTER} days late.",
    ]


def render(conn, lease_id: int) -> list[str]:
    lease = leases.get(conn, lease_id)
    tenant = tenants_repo.get(conn, lease["tenant_id"])
    unit = units_repo.get(conn, lease["unit_id"])
    name = ops_repo.setting(conn, "facility_name", facility.DEFAULT_NAME)
    lines = [
        name,
        f"rental agreement for lease {lease['id']}",
        f"tenant | {tenant['name']} ({tenant['id']})",
        f"unit | {unit['id']} ({unit['size']}, {unit['width_ft']}x{unit['depth_ft']})",
        f"start | {lease['start_on']}",
        f"monthly rent | {fmt(lease['rate_cents'])}",
        f"protection plan | {lease['insurance_plan'] or 'none'}",
        f"gate code | {tenant['gate_code']}",
    ]
    return lines + terms()
