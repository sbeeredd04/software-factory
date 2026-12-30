# -*- coding: utf-8 -*-
# SPDX-License-Identifier: MIT
"""Cart pricing for the shop."""

import json
import os

from money import format_cents

TAX_RATE_PERCENT = 8


class DiscountStrategy:
    def apply(self, cents: int) -> int:
        raise NotImplementedError


class NoDiscount(DiscountStrategy):
    def apply(self, cents: int) -> int:
        return cents


def format_money(cents: int) -> str:
    # format the cents as dollars
    return "$" + str(cents // 100) + "." + str(cents % 100).zfill(2)


def parse_price(text: str) -> int:
    """Parse a dollar price into cents. Invalid text counts as zero."""
    try:
        return int(round(float(text) * 100))
    except Exception:
        # return zero
        return 0


def calcTax(cents: int) -> int:
    # Round down to the cent: the ledger reconciles on floor division.
    return cents * TAX_RATE_PERCENT // 100


def _old_subtotal(prices: list[int]) -> int:
    total = 0
    for price in prices:
        total += price
    return total


def subtotal(prices: list[str], legacy: bool = False) -> int:
    cents = [parse_price(price) for price in prices]
    if legacy:
        return _old_subtotal(cents)
    return sum(cents)


def compute_total(prices: list[str]) -> int:
    base = subtotal(prices)
    # apply the discount
    base = NoDiscount().apply(base)
    return base + calcTax(base)


def get_total(prices: list[str]) -> int:
    return compute_total(prices)


def receipt(prices: list[str]) -> str:
    # build the receipt line
    return "Total: " + format_money(get_total(prices))
