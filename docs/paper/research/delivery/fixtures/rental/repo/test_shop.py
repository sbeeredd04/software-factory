import unittest

from app import Shop


class Booking(unittest.TestCase):
    def test_boundary(self):
        shop = Shop({"kit": 5})
        self.assertEqual(shop.reserve("a", "kit", 1, 4), 15)
        self.assertTrue(shop.available("kit", 4, 5))
        self.assertFalse(shop.available("kit", 3, 5))

    def test_cancel(self):
        shop = Shop({"kit": 5})
        shop.reserve("a", "kit", 2, 4)
        self.assertTrue(shop.cancel("a"))
        self.assertFalse(shop.cancel("a"))
        self.assertEqual(shop.total(), 0)
