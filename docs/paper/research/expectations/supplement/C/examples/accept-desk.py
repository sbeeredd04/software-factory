# run: python3 -B -m unittest test_desk_example.py
# at: test_desk_example.py
import unittest

import product


class DeskExample(unittest.TestCase):
    def test_island_drum_overdue(self):
        self.assertEqual(
            product.evaluate("island_drum_soiled_overdue"),
            {"bay": "wash", "wash_cents": 1050, "rebate_cents": 3000, "delay_cents": 500},
        )

    def test_inland_crate(self):
        self.assertEqual(product.evaluate("inland_crate_soiled_prompt")["rebate_cents"], 1200)

    def test_scans(self):
        self.assertEqual(product.tally([["Q", "in"], ["Q", "in"], ["L", "in"], ["Q", "out"]]), 1)
