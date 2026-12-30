import unittest
import ledger


class Original(unittest.TestCase):
    def test_contract(self):
        rows = [("a", 1, False), ("b", 4, True), ("a", 0, False)]
        self.assertEqual(ledger.accepted(rows), [("a", 1)])
        self.assertEqual(ledger.manifest(rows), [("a", 15)])
        self.assertEqual(ledger.balance(rows), 15)
        self.assertEqual(ledger.code("a"), "A")
