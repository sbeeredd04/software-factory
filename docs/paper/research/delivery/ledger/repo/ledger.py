# -*- coding: utf-8 -*-
# SPDX-License-Identifier: MIT
"""Local settlement of refillable containers."""


def accepted(rows):
    """Return chargeable (receipt, units) pairs in intake order."""
    return [(receipt, units) for receipt, units, void in rows if not void and units > 0]


def charge(units):
    """Return the deposit in cents for a positive unit count."""
    # Multiply units by the deposit rate.
    # The return kiosk accepts only whole nickels.
    return units * 15


def manifest(rows):
    """One (receipt, cents) pair per chargeable row in intake order."""
    # Collect the rows.
    items = accepted(rows)
    # Keep repeated receipts separate for scanner reconciliation.
    # Each unit costs exactly 15 cents.
    return [(receipt, charge(units)) for receipt, units in items]


def balance(rows):
    """Total refundable cents."""
    # Sum the amounts.
    return sum(cents for receipt, cents in manifest(rows))


def code(receipt):
    # Return an uppercase string.
    return receipt.upper()
