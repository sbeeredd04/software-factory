import unittest

import app


class Fixture(unittest.TestCase):
    def setUp(self):
        self.d = app.Depot({"D": 10, "B": 8, "C": 6, "A": 10},
                           {"A": 7, "B": 5, "C": 8, "D": 9})
        self.d.load("x", "A", 9)
        self.d.cancel("x")
        self.d.load("c", "A", 3)
        self.d.load("b", "A", 2)
        self.d.load("a", "A", 3)
        self.d.load("m", "B", 6)
        self.d.prices.update(A=3, B=3, C=3, D=7)


class Legacy(Fixture):
    def test_manifest(self):
        d = self.d
        self.assertEqual((d.total(), d.fee("a"), d.fee("x")), (86, 21, 0))
        self.assertEqual(d.manifest("A"), ["a", "b", "c"])
        self.assertEqual(d.load("q", "A", 2), 6)
        self.assertEqual(d.free("A"), 0)
        self.assertTrue(d.cancel("a"))
        self.assertFalse(d.cancel("a"))
        self.assertEqual(d.manifest("A"), ["b", "c", "q"])
        self.assertEqual((d.free("A"), d.total()), (3, 71))

    def test_errors(self):
        d = self.d
        for args in [("x", "D", 3), ("c", "B", 1), ("z", "A", 3),
                     ("z", "?", 2), ("z", "C", 0), ("z", "D", -1)]:
            self.assertRaises(ValueError, d.load, *args)
        self.assertRaises(ValueError, d.free, "?")
        self.assertRaises(ValueError, d.manifest, "?")
        self.assertRaises(KeyError, d.fee, "z")
        self.assertRaises(KeyError, d.cancel, "z")
        self.assertEqual((d.total(), d.free("A")), (86, 2))


class Outcome01(Fixture):
    def test_weigh(self):
        d = self.d
        for key, n in [("x", 1), ("a", 0), ("b", 5)]:
            self.assertRaises(ValueError, d.reweigh, key, n)
        self.assertRaises(KeyError, d.reweigh, "?", 1)
        self.assertEqual((d.fee("b"), d.free("A")), (14, 2))
        self.assertEqual(d.reweigh("b", 4), 28)
        self.assertEqual((d.total(), d.free("A")), (100, 0))
        self.assertEqual(d.reweigh("b", 1), 7)
        self.assertEqual(d.free("A"), 3)


class Outcome02(Fixture):
    def test_rank(self):
        d = self.d
        self.assertEqual(d.report(), [("A", 3, 2, 56), ("B", 1, 2, 30),
                                      ("C", 0, 6, 0), ("D", 0, 10, 0)])
        n = 10**20
        big = app.Depot({"A": n, "Z": n + 1}, {"A": 1, "Z": 1})
        big.load("a", "A", n - 1)
        big.load("z", "Z", n)
        self.assertEqual(big.report(), [("Z", 1, 1, n), ("A", 1, 1, n - 1)])


class Outcome03(Fixture):
    def test_assign(self):
        d = self.d
        self.assertEqual(d.choose(2), "A")
        self.assertEqual(d.choose(1, exclude=["A"]), "B")
        self.assertEqual(d.choose(3), "C")
        self.assertIsNone(d.choose(7, ["D"]))
        d.prices["D"] = 2
        self.assertEqual(d.choose(1), "D")
        self.assertRaises(ValueError, d.choose, 0)
        self.assertRaises(ValueError, d.choose, 1, ["B", "?"])
        self.assertEqual(d.free("D"), 10)


class Outcome04(Fixture):
    def test_merge(self):
        d = self.d
        d.load("q", "A", 1)
        for key in ["a", "m", "x", "q"]:
            self.assertRaises(ValueError, d.combine, "a", key)
        self.assertEqual(d.combine("a", "b"), 35)
        self.assertEqual((d.total(), d.free("A")), (89, 1))
        self.assertEqual(d.manifest("A"), ["a", "c", "q"])
        self.assertFalse(d.cancel("b"))
        self.assertRaises(ValueError, d.load, "b", "C", 1)
        d.cancel("a")
        self.assertEqual(d.free("A"), 6)


class Outcome05(Fixture):
    def test_batch(self):
        d = self.d
        row = ("k", "B", 1)
        for other in [("k", "C", 1), ("m", "D", 1), ("y", "B", 2)]:
            self.assertRaises(ValueError, d.load_many, [row, other])
            self.assertRaises(KeyError, d.fee, "k")
            self.assertEqual(d.total(), 86)
        self.assertEqual(d.load_many([row, ("y", "B", 1), ("z", "D", 2)]), 20)
        self.assertEqual(d.load_many([]), 0)
        self.assertEqual((d.total(), d.free("B")), (106, 0))


class Outcome06(Fixture):
    def test_plan(self):
        d = self.d
        for n, plan in [(0, []), (2, []), (5, ["a"]), (6, ["a", "c"]), (10, ["a", "c", "b"])]:
            self.assertEqual(d.unload_plan("A", n), plan)
        for n in [-1, 11]:
            self.assertRaises(ValueError, d.unload_plan, "A", n)
        self.assertEqual((d.manifest("A"), d.free("A")), (["a", "b", "c"], 2))


class Outcome07(Fixture):
    def test_exchange(self):
        d = self.d
        for key in ["a", "x", "m"]:
            self.assertRaises(ValueError, d.swap, "c", key)
        self.assertEqual(d.total(), 86)
        d.prices["A"] = 4
        d.cancel("a")
        self.assertEqual(d.swap("c", "m"), (9, 24))
        d.prices["B"] = 2
        self.assertEqual((d.manifest("A"), d.manifest("B")), (["b", "m"], ["c"]))
        self.assertEqual((d.free("A"), d.free("B"), d.total()), (2, 5, 47))
