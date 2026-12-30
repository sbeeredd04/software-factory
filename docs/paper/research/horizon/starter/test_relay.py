import unittest

from relay import simulate


class Shuttle(unittest.TestCase):
    def test_payment_and_cancellation(self):
        result = simulate(dict(trips={"d": [4, 3]}, events=[
            ["book", "a", "d", 2], ["pay", "a", 6], ["cancel", "a"]]))
        self.assertEqual((result["held"], result["trips"]["d"]["free"]), (6, 4))

    def test_waiting_list(self):
        result = simulate(dict(trips={"d": [2, 5]}, events=[
            ["book", "a", "d", 2], ["book", "b", "d", 1], ["cancel", "a"]]))
        self.assertEqual(result["trips"]["d"]["queue"], ["b"])
        self.assertEqual(result["trips"]["d"]["manifest"], [])

    def test_move_fits_before_debit(self):
        result = simulate(dict(trips={"from": [4, 3], "to": [2, 5]}, events=[
            ["book", "a", "from", 2], ["move", "a", "to"]]))
        self.assertEqual(result["trips"]["to"]["manifest"], ["a"])
        self.assertEqual(result["trips"]["to"]["free"], 0)
