import unittest

import app


class Fixture(unittest.TestCase):
    def setUp(self):
        self.k = k = app.Kiosk({"ink": 5, "pen": 11, "box": 3, "gum": 13})
        k.buy("a", [("ink", 1), ("pen", 2), ("box", 2), ("ink", 3)])
        k.refund(1, "ink", 1)
        k.refund(1, "box", 1)
        k.prices.update(ink=7, pen=8, box=4)
        k.buy("b", [("box", 3), ("ink", 4)])
        k.buy("a", [("pen", 3)])
        k.refund(3, "pen", 2)
        k.buy("c", [("box", 2)])
        k.refund(4, "box", 2)

    def check_old(self):
        k = self.k
        self.assertEqual([k.balance(i) for i in range(1, 5)], [40, 40, 8, 0])
        self.assertEqual([k.spent(name) for name in "abcd"], [48, 40, 0, 0])
        self.assertEqual(k.total(), 88)


class Legacy(Fixture):
    def test_old_prices(self):
        k = self.k
        self.check_old()
        k.prices["ink"] = 13
        self.assertEqual(k.refund(1, "ink", 3), 15)
        self.assertEqual(k.refund(2, "ink", 2), 14)
        self.assertEqual(k.buy("a", [("ink", 1)]), 5)
        self.assertEqual((k.total(), k.spent("a"), k.spent("b")), (72, 46, 26))

    def test_invalid_sales(self):
        k = self.k
        for basket in [[], [("ink", 1), ("?", 2)], [("pen", 0)], [("box", 2), ("box", -1)]]:
            self.assertRaises(ValueError, k.buy, "a", basket)
        self.check_old()
        self.assertEqual(k.buy("b", [("gum", 1)]), 5)

    def test_invalid_refunds(self):
        k = self.k
        for args in [(1, "ink", 4), (1, "box", 0), (1, "box", -2),
                     (2, "gum", 1), (3, "?", 1), (4, "box", 1)]:
            self.assertRaises(ValueError, k.refund, *args)
        self.check_old()
        self.assertEqual(k.refund(1, "box", 1), 3)
        self.assertEqual(k.balance(1), 37)

    def test_receipt_ids(self):
        k = self.k
        for n in [-3, 0, 5, 100]:
            self.assertRaises(KeyError, k.balance, n)
            self.assertRaises(KeyError, k.refund, n, "box", 1)
        self.check_old()

    def test_new_store(self):
        prices = {"gum": 17}
        k = app.Kiosk(prices)
        prices["gum"] = 4
        self.assertEqual((k.total(), k.spent("a")), (0, 0))
        self.assertEqual(k.buy("a", [("gum", 2)]), 1)
        self.assertEqual(k.refund(1, "gum", 2), 34)
        self.assertEqual((k.balance(1), k.total()), (0, 0))


class Outcome01(Fixture):
    def test_quote(self):
        k = self.k
        rows = [("ink", 1), ("gum", 1), ("ink", 1)]
        self.assertEqual([k.quote(rows, r) for r in (0, 5000, 10000)], [27, 14, 0])
        n = 10**22 + 3
        self.assertEqual(k.quote([("ink", n)], 3333), 7*n - 7*n*3333//10000)
        for basket, rate in [(rows, -1), (rows, 10001), ([], 0), ([("pen", -1)], 20)]:
            self.assertRaises(ValueError, k.quote, basket, rate)
        self.check_old()
        self.assertEqual(k.buy("d", rows), 5)


class Outcome02(Fixture):
    def test_round(self):
        k = self.k
        self.assertEqual([k.tax(1, r) for r in [0, 124, 125, 625, 10000]], [0, 0, 1, 3, 40])
        self.assertEqual(k.tax(4, 10000), 0)
        self.assertRaises(KeyError, k.tax, 0, 2)
        self.assertRaises(ValueError, k.tax, 1, 10001)
        self.check_old()
        n = 10**22 + 1
        i = k.buy("b", [("ink", n)])
        self.assertEqual(k.tax(i, 5000), (7*n+1)//2)


class Outcome03(Fixture):
    def test_payments(self):
        k = self.k
        self.assertEqual(k.installments(1, 3), [14, 13, 13])
        self.assertEqual(k.installments(4, 2), [0, 0])
        self.assertEqual(k.installments(3, 10), [1]*8 + [0, 0])
        self.assertRaises(ValueError, k.installments, 2, 0)
        self.assertRaises(KeyError, k.installments, 6, 1)
        self.check_old()


class Outcome04(Fixture):
    def test_grouped(self):
        k = self.k
        self.assertEqual([k.savings(i) for i in (1, 2, 3, 4)], [8, 8, 0, 0])
        self.check_old()
        n = 10**9
        i = k.buy("d", [("gum", n), ("box", 2)])
        self.assertEqual(k.savings(i), 8 + ((n+2)//3-2)*13)


class Outcome05(Fixture):
    def test_aggregate(self):
        k = self.k
        self.assertEqual(k.inventory(), {
            "ink": (7, 1, 43), "box": (4, 3, 15), "pen": (3, 2, 30), "gum": (0, 0, 0)})
        self.check_old()
        k.refund(1, "ink", 1)
        self.assertEqual(k.inventory()["ink"], (6, 2, 38))


class Outcome06(Fixture):
    def test_ranking(self):
        k = self.k
        self.assertEqual(k.leaders(8), [("a", 48), ("b", 40)])
        self.assertEqual(k.leaders(0), [])
        self.assertRaises(ValueError, k.leaders, -1)
        self.check_old()
        k.refund(3, "pen", 1)
        self.assertEqual(k.leaders(1), [("a", 40)])
        k.refund(1, "box", 1)
        self.assertEqual(k.leaders(1), [("b", 40)])


class Outcome07(Fixture):
    def test_lookup(self):
        k = self.k
        self.assertEqual(k.find("a", "pen"), [3, 1])
        self.assertEqual(k.find("a", "ink"), [1])
        self.assertEqual(k.find("c", "box"), [])
        self.assertEqual(k.find("d", "pen"), [])
        self.assertRaises(ValueError, k.find, "a", "?")
        self.check_old()
        k.refund(1, "pen", 2)
        self.assertEqual(k.find("a", "pen"), [3])


class Outcome08(Fixture):
    def test_full(self):
        k = self.k
        self.assertEqual(k.return_all(1), 40)
        self.assertEqual(k.return_all(1), 0)
        self.assertEqual(k.return_all(4), 0)
        self.assertRaises(ValueError, k.refund, 1, "ink", 1)
        self.assertRaises(KeyError, k.return_all, 0)
        self.assertEqual((k.balance(1), k.total(), k.spent("a")), (0, 48, 8))


class Outcome09(Fixture):
    def test_reversal(self):
        k = self.k
        for args in [(1, "box", 2), (1, "pen", 1), (2, "gum", 1), (3, "pen", 0)]:
            self.assertRaises(ValueError, k.undo, *args)
        self.check_old()
        self.assertEqual(k.undo(1, "ink", 1), 5)
        self.assertEqual(k.undo(4, "box", 1), 4)
        self.assertEqual((k.total(), k.spent("c")), (97, 4))
        self.assertEqual(k.refund(1, "ink", 4), 20)
        self.assertRaises(ValueError, k.undo, 4, "box", 2)


class Outcome10(Fixture):
    def test_atomic(self):
        k = self.k
        row = (1, "ink", 2)
        for error, extra in [(ValueError, row), (KeyError, (8, "box", 1)),
                             (ValueError, (4, "box", 1))]:
            self.assertRaises(error, k.refund_many, [row, (3, "pen", 1), extra])
            self.check_old()
        self.assertEqual(k.refund_many([]), 0)
        self.assertEqual(k.refund_many([row, (2, "ink", 2), (1, "ink", 1)]), 29)
        self.assertEqual((k.total(), k.spent("b")), (59, 26))


class Outcome11(Fixture):
    def test_exchange(self):
        k = self.k
        basket = [("box", 1), ("ink", 1)]
        self.assertRaises(ValueError, k.exchange, 1, "ink", 2, [("?", 1)])
        self.assertRaises(ValueError, k.exchange, 1, "ink", 4, basket)
        self.check_old()
        self.assertEqual(k.exchange(1, "ink", 3, basket), (5, -4))
        self.assertEqual((k.balance(1), k.balance(5), k.spent("a")), (25, 11, 44))
        self.assertRaises(ValueError, k.refund, 1, "ink", 1)
        self.assertEqual(k.refund(5, "ink", 1), 7)


class Outcome12(Fixture):
    def test_owner(self):
        k = self.k
        self.assertRaises(ValueError, k.reassign, 1, "a")
        self.assertRaises(ValueError, k.reassign, 4, "d")
        self.assertRaises(KeyError, k.reassign, -1, "b")
        self.check_old()
        self.assertEqual(k.reassign(1, "d"), "a")
        self.assertEqual((k.spent("a"), k.spent("d"), k.total()), (8, 40, 88))
        self.assertRaises(ValueError, k.refund, 1, "ink", 4)
        self.assertEqual(k.refund(1, "ink", 1), 5)
        self.assertEqual(k.spent("d"), 35)
