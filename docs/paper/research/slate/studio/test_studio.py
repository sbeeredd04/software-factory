import unittest

from cards import card
from kiln import pickup, price


class FiringTests(unittest.TestCase):
    def test_regular_orders(self):
        for pieces in (1, 3, 15, 40):
            with self.subTest(pieces=pieces):
                self.assertEqual(price(pieces), 9 * pieces)
                self.assertEqual(price(pieces, club=False, rush=False), 9 * pieces)

    def test_small_club_orders(self):
        self.assertEqual(price(1, club=True), 9)
        self.assertEqual(price(4, club=True), 36)

    def test_rush_fee_is_per_firing(self):
        for club in (False, True):
            for pieces in (1, 12, 40):
                with self.subTest(club=club, pieces=pieces):
                    self.assertEqual(price(pieces, rush=True, club=club), 9 * pieces + 5)


class PrintingTests(unittest.TestCase):
    def test_pickup_slip_identifies_the_shelf(self):
        for code in ("A", "04b", "002aX1Z90"):
            with self.subTest(code=code):
                label, separator, location = pickup(code).partition(": ")
                self.assertTrue(label.strip())
                self.assertEqual(separator, ": ")
                self.assertEqual(location, code)

    def test_count_cards(self):
        self.assertEqual(card("0", 1), "0 / 1")
        self.assertEqual(card("04b", 12), "04b / 12")
        self.assertEqual(card(code="002aX1Z90", count=40), "002aX1Z90 / 40")


if __name__ == "__main__":
    unittest.main()
