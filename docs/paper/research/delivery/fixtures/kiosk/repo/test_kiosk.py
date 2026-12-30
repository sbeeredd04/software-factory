import unittest

from app import Kiosk


class Register(unittest.TestCase):
    def test_sale(self):
        store = Kiosk({"ink": 7})
        self.assertEqual(store.buy("A", [("ink", 1), ("ink", 2)]), 1)
        self.assertEqual(store.spent("A"), 21)
        self.assertEqual(store.spent("B"), 0)

    def test_refund(self):
        store = Kiosk({"ink": 7})
        store.buy("A", [("ink", 2)])
        store.prices["ink"] = 3
        self.assertEqual(store.refund(1, "ink", 1), 7)
        self.assertEqual(store.total(), 7)
        self.assertRaises(ValueError, store.refund, 1, "ink", 2)
