import unittest

import app


class Fixture(unittest.TestCase):
    def setUp(self):
        self.s = app.Shop({"kit": 7, "cam": 3, "bag": 11})
        self.s.reserve("b", "kit", 8, 11)
        self.s.reserve("a", "kit", 2, 6)
        self.s.reserve("d", "kit", 6, 8)
        self.s.cancel("d")
        self.s.reserve("c", "cam", 4, 7)
        self.s.rates.update(kit=5, cam=2, bag=13)


class Legacy(Fixture):
    def test_prices(self):
        s = self.s
        self.assertEqual((s.total(), s.amount("a"), s.amount("d")), (58, 28, 0))
        self.assertEqual(s.reserve("f", "kit", 0, 2), 10)
        self.assertEqual(s.reserve("g", "kit", 6, 8), 10)
        self.assertEqual(s.total(), 78)
        self.assertTrue(s.cancel("a"))
        self.assertFalse(s.cancel("a"))
        self.assertTrue(s.available("kit", 2, 6))
        self.assertEqual(s.total(), 50)

    def test_errors(self):
        s = self.s
        for args in [("kit", 0, 0), ("kit", -1, 2), ("kit", 4, 2), ("none", 0, 1)]:
            self.assertRaises(ValueError, s.available, *args)
            self.assertRaises(ValueError, s.reserve, "n", *args)
        for key in ["a", "d"]:
            self.assertRaises(ValueError, s.reserve, key, "bag", 0, 2)
        self.assertRaises(ValueError, s.reserve, "n", "kit", 1, 10)
        self.assertRaises(KeyError, s.amount, "n")
        self.assertRaises(KeyError, s.cancel, "n")
        self.assertEqual(s.total(), 58)


class Outcome01(Fixture):
    def test_move(self):
        s = self.s
        for args in [("a", 5, 9), ("d", 0, 1), ("a", 3, 3)]:
            self.assertRaises(ValueError, s.move, *args)
        self.assertRaises(KeyError, s.move, "?", 0, 1)
        self.assertEqual(s.amount("a"), 28)
        self.assertEqual(s.move("a", 3, 8), 35)
        self.assertTrue(s.available("kit", 2, 3))
        self.assertFalse(s.available("kit", 7, 8))
        self.assertEqual(s.total(), 65)


class Outcome02(Fixture):
    def test_gaps(self):
        s = self.s
        self.assertEqual(s.gaps("kit", 0, 14), [(0, 2), (6, 8), (11, 14)])
        self.assertEqual(s.gaps("kit", 3, 7), [(6, 7)])
        self.assertEqual(s.gaps("kit", 9, 10), [])
        s.cancel("b")
        self.assertEqual(s.gaps("kit", 2, 12), [(6, 12)])
        self.assertRaises(ValueError, s.gaps, "kit", 2, 2)


class Outcome03(Fixture):
    def test_search(self):
        s = self.s
        self.assertEqual([s.earliest("kit", d, n) for d, n in [(0, 2), (1, 2), (3, 3), (7, 1)]],
                         [0, 6, 11, 7])
        self.assertRaises(ValueError, s.earliest, "kit", 1, 0)
        self.assertRaises(ValueError, s.earliest, "bad", 1, 3)
        s.reserve("long", "kit", 11, 10**9)
        self.assertEqual(s.earliest("kit", 4, 3), 10**9)


class Outcome04(Fixture):
    def test_split(self):
        s = self.s
        for k, d in [("b", 4), ("d", 3), ("q", 2), ("q", 6)]:
            self.assertRaises(ValueError, s.split, "a", k, d)
        self.assertEqual(s.split("a", "q", 3), (7, 21))
        self.assertEqual(s.total(), 58)
        s.cancel("q")
        self.assertFalse(s.available("kit", 2, 3))
        self.assertTrue(s.available("kit", 3, 6))
        self.assertEqual(s.total(), 37)


class Outcome05(Fixture):
    def test_batch(self):
        s = self.s
        a = ("x", "kit", 6, 7)
        for b in [("y", "kit", 6, 8), ("b", "bag", 1, 2), ("x", "cam", 0, 1)]:
            self.assertRaises(ValueError, s.reserve_many, [a, b])
            self.assertRaises(KeyError, s.amount, "x")
            self.assertEqual(s.total(), 58)
        self.assertEqual(s.reserve_many([a, ("y", "kit", 7, 8)]), 10)
        self.assertEqual(s.reserve_many([]), 0)
        self.assertEqual(s.total(), 68)


class Outcome06(Fixture):
    def test_income(self):
        s = self.s
        self.assertEqual(s.revenue(4, 9), {"kit": 21, "cam": 9, "bag": 0})
        s.reserve("m", "kit", 6, 7)
        self.assertEqual(s.revenue(5, 8), {"kit": 12, "cam": 6, "bag": 0})
        self.assertRaises(ValueError, s.revenue, -1, 2)
        self.assertEqual(s.total(), 63)


class Outcome07(Fixture):
    def test_switch(self):
        s = self.s
        for item in ["kit", "cam", "missing"]:
            self.assertRaises(ValueError, s.transfer, "a", item)
        self.assertRaises(ValueError, s.transfer, "d", "bag")
        self.assertEqual(s.amount("a"), 28)
        self.assertEqual(s.transfer("a", "bag"), 52)
        s.rates["bag"] = 1
        self.assertTrue(s.available("kit", 2, 6))
        self.assertFalse(s.available("bag", 3, 4))
        self.assertEqual(s.total(), 82)
