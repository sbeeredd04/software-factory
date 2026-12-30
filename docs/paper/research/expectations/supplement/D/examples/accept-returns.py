# run: python3 -B -m unittest test_frozen_returns.py
# at: test_frozen_returns.py
import unittest

import product


class ReturnDesk(unittest.TestCase):
    def test_independent_charges(self):
        self.assertEqual(product.evaluate("island_crate_soiled_overdue"),
                         dict(bay="wash", wash_cents=450, rebate_cents=1500, delay_cents=250))
        self.assertEqual(product.evaluate("island_drum_soiled_overdue"),
                         dict(bay="wash", wash_cents=1050, rebate_cents=3000, delay_cents=500))

    def test_inland_rebate(self):
        self.assertEqual(product.evaluate("inland_crate_soiled_prompt")["rebate_cents"], 1200)

    def test_duplicate_arrivals_do_not_survive_departure(self):
        scans = [["Q", "in"], ["Q", "in"], ["L", "in"], ["Q", "out"]]
        self.assertEqual(product.tally(scans), 1)
