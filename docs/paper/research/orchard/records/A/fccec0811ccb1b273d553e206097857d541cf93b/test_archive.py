import json
import unittest
from copy import deepcopy

import stock
from test_stock import hold, lot


class ArchiveTests(unittest.TestCase):
    def setUp(self):
        self.cards = [
            lot("Z", "pea", 11, 2, [hold(3, 8), hold(4, 6), hold(1, 9, "released")]),
            lot("A", "bean", 0, 1),
        ]
        self.cards[0]["notes"] = {"field": "north"}
        self.archive = {
            "version": 2,
            "order": ["Z", "A"],
            "records": {
                "A": {"crop": "bean", "units": 0, "sealed": 1, "holds": []},
                "Z": {
                    "crop": "pea",
                    "units": 11,
                    "sealed": 2,
                    "holds": [hold(3, 8), hold(4, 6), hold(1, 9, "released")],
                    "notes": {"field": "north"},
                },
            },
        }

    def test_v2_writes_complete_cards_without_mutation(self):
        original = deepcopy(self.cards)
        encoded = stock.dump(self.cards)
        self.assertIsInstance(encoded, str)
        decoded = json.loads(encoded)
        self.assertIs(type(decoded["version"]), int)
        self.assertEqual(decoded, self.archive)
        self.assertEqual(self.cards, original)
        self.assertEqual(stock.load(encoded), original)

    def test_v2_reads_explicit_order_before_using_live_and_sealed_counts(self):
        restored = stock.load(json.dumps(self.archive))
        self.assertEqual(restored, self.cards)
        self.assertEqual(stock.by_crop(restored, 6), {"pea": 8, "bean": 0})
        self.assertEqual(stock.frozen(restored), {"Z": 2, "A": 1})

    def test_v1_still_loads(self):
        saved = json.dumps({"version": 1, "lots": self.cards})
        self.assertEqual(stock.load(saved), self.cards)

    def test_empty_archive(self):
        saved = stock.dump([])
        self.assertEqual(json.loads(saved), {"version": 2, "order": [], "records": {}})
        self.assertEqual(stock.load(saved), [])

    def test_unsupported_version(self):
        with self.assertRaises(ValueError):
            stock.load('{"version": 3, "lots": []}')
