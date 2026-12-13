"""Command registration. Each module adds its subcommands with a handler(conn, args) that
returns the lines to print."""
from lockbay.commands import (accounting, admin, analysis, autopay, back_office, gate_codes, holds, military, vacate_notices, billing, collections, desk, facility_ops, gate,
                              insights, leases, management, notices, operations, payments, promos, reports, shop, tenants,
                              units, waitlist)

REGISTRY = [
    units.register,
    tenants.register,
    leases.register,
    billing.register,
    payments.register,
    promos.register,
    gate.register,
    waitlist.register,
    collections.register,
    reports.register,
    shop.register,
    operations.register,
    back_office.register,
    accounting.register,
    management.register,
    facility_ops.register,
    insights.register,
    desk.register,
    notices.register,
    admin.register,
    analysis.register,
    autopay.register,
    holds.register,
    gate_codes.register,
    military.register,
    vacate_notices.register,
]
