"""Check the ticket price after applying the per-seat discount cap."""

import subprocess
import sys
import unittest

from left import MEMBER
from right import EARLY


class PriceRule(unittest.TestCase):
    def test_total_with_price_floor(self):
        seats = 10
        discount = min(MEMBER + EARLY, 5)
        expected = seats * (10 - discount)
        command = [sys.executable, "-B", "app.py", "total", str(seats)]
        self.assertEqual(
            subprocess.check_output(command),
            f"{expected}\n".encode(),
            f"Hall price rule failed for {seats} seats (minimum 5 per seat)",
        )


if __name__ == "__main__":
    unittest.main()
