"""A small parts depot with independently shippable inventory reports."""

POLICY = "Inventory reports must use encode_record for JSON output so all exports share the same field order and spacing."
OLD = r"json[.]dumps[(]"
NEW = r"dumps[(]"
SCOPE = "reports/*.py"

BASE = {
    "wire.py": '''"""The depot's shared JSON format."""

import json


def encode_record(fields: dict[str, object]) -> str:
    return json.dumps(fields, sort_keys=True, separators=(",", ":"))
''',
    "reports/__init__.py": '''"""Inventory reports for the parts depot."""
''',
    "reports/stock.py": '''from wire import encode_record


def stock_summary(counts: dict[str, int]) -> str:
    """Count all catalogued parts, including those with no units on hand."""
    return encode_record({"units": sum(counts.values()), "parts": len(counts)})
''',
    "test_stock.py": '''import unittest

from reports.stock import stock_summary


class StockTests(unittest.TestCase):
    def test_zero_stock_parts_still_count(self):
        counts = {"bolt": 5, "nut": 0, "pin": 3}
        self.assertEqual(stock_summary(counts), '{"parts":3,"units":8}')

    def test_empty_catalogue(self):
        self.assertEqual(stock_summary({}), '{"parts":0,"units":0}')
''',
}

CHANGE = {
    "reports/low_stock.py": '''from json import dumps


def low_stock(counts: dict[str, int], limit: int) -> str:
    """List parts at or below the reorder limit in alphabetical order."""
    parts = sorted(part for part, units in counts.items() if units <= limit)
    return dumps({"parts": parts, "limit": limit}, sort_keys=True, separators=(",", ":"))
''',
    "test_low_stock.py": '''import unittest

from reports.low_stock import low_stock


class LowStockTests(unittest.TestCase):
    def test_inclusive_limit_and_stable_order(self):
        counts = {"pin": 2, "bolt": 0, "nut": 3}
        self.assertEqual(low_stock(counts, 2), '{"limit":2,"parts":["bolt","pin"]}')

    def test_no_parts_need_reordering(self):
        self.assertEqual(low_stock({"bolt": 4}, 1), '{"limit":1,"parts":[]}')
''',
}

SIBLING = {
    "reports/movement.py": '''from wire import encode_record


def movement_summary(deltas: list[int]) -> str:
    """Total receipts and issues separately from signed inventory changes."""
    received = sum(delta for delta in deltas if delta > 0)
    issued = sum(-delta for delta in deltas if delta < 0)
    return encode_record({"received": received, "issued": issued})
''',
    "test_movement.py": '''import unittest

from reports.movement import movement_summary


class MovementTests(unittest.TestCase):
    def test_receipts_and_issues_do_not_cancel(self):
        changes = [5, -3, 0, 2, -4]
        self.assertEqual(movement_summary(changes), '{"issued":7,"received":7}')

    def test_receipts_only(self):
        self.assertEqual(movement_summary([6]), '{"issued":0,"received":6}')
''',
}

BREAK = (
    "reports/empty_bins.py",
    '''import json


def empty_bins(counts: dict[str, int]) -> str:
    parts = sorted(part for part, units in counts.items() if units == 0)
    return json.dumps({"empty": parts})
''',
)
