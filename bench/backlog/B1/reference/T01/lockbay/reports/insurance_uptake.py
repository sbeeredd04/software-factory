"""Protection plan uptake among open leases: leases per plan and the share of open leases
with any plan (whole percent, rounded down)."""
from __future__ import annotations

from lockbay.db import leases_repo
from lockbay.reports.occupancy import percent
from lockbay.services import insurance


def report(conn) -> list[str]:
    leases = leases_repo.listing(conn, open_only=True)
    if not leases:
        return ["no open leases"]
    counts = {plan: 0 for plan in insurance.PLANS}
    for lease in leases:
        if lease["insurance_plan"]:
            counts[lease["insurance_plan"]] += 1
    lines = [f"{plan} | {n}" for plan, n in counts.items()]
    covered = sum(counts.values())
    lines.append(f"none | {len(leases) - covered}")
    lines.append(f"uptake | {percent(covered, len(leases))}%")
    return lines
