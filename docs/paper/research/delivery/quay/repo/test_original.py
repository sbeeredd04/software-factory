import unittest

from quay import ledger, manifest


class Legacy(unittest.TestCase):
    def test_dock_balance(self):
        rows = [(3, "B", "x", 2), (3, "A", "y", 1), (3, "B", "x", -2)]
        self.assertEqual(ledger(rows), {"B": 0, "A": 1})
        self.assertEqual(manifest(rows), [(3, "x"), (3, "y"), (3, "x")])

    def test_empty(self):
        self.assertEqual(ledger([]), {})
        self.assertEqual(manifest([]), [])
