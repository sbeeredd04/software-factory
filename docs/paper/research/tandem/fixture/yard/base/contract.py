"""Check the minimum trip count against the platform and wagon limits."""

import subprocess
import sys
import unittest

from left import MOTOR
from right import CARS


class TripRule(unittest.TestCase):
    def test_minimum_trips(self):
        wagons = 10
        capacity = max(n for n in range(1, 5) if MOTOR + n * CARS <= 18)
        expected = min(n for n in range(1, wagons + 1) if n * capacity >= wagons)
        command = [sys.executable, "-B", "app.py", "trips", str(wagons)]
        self.assertEqual(
            subprocess.check_output(command),
            f"{expected}\n".encode(),
            f"Yard trip rule failed for {wagons} wagons (platform 18, at most 4 per trip)",
        )


if __name__ == "__main__":
    unittest.main()
