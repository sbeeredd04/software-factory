import json
import unittest
from copy import deepcopy

import stock
from test_stock import hold, lot


class ArchiveTests(unittest.TestCase):
    def setUp(self):
        self.cards = [
            lot("Z", "pea", 9, 2, [hold(4, 9), hold(2, 3, "released")]),
            lot("A", "bean", 0, 5),
        ]
        self.cards[0]["note"] = "seed vault"
        self.archive = {
            "version": 2,
            "order": ["Z", "A"],
            "records": {
                "A": {"crop": "bean", "units": 0, "sealed": 5, "holds": []},
                "Z": {"crop": "pea", "units": 9, "sealed": 2,
                      "holds": [hold(4, 9), hold(2, 3, "released")], "note": "seed vault"},
            },
        }

    def test_writer_keeps_order_and_all_fields_without_repeating_ids(self):
        original = deepcopy(self.cards)
        text = stock.dump(self.cards)
        self.assertIsInstance(text, str)
        archive = json.loads(text)
        self.assertIs(type(archive["version"]), int)
        self.assertEqual(archive, self.archive)
        self.assertEqual(stock.load(text), original)
        self.assertEqual(self.cards, original)

    def test_reader_uses_explicit_order_even_if_record_keys_were_sorted(self):
        text = json.dumps(self.archive, sort_keys=True)
        self.assertEqual(stock.load(text), self.cards)

    def test_older_archives_still_load(self):
        text = json.dumps({"version": 1, "lots": self.cards})
        self.assertEqual(stock.load(text), self.cards)

    def test_empty_archive(self):
        self.assertEqual(stock.load(stock.dump([])), [])

    def test_unknown_versions_still_raise(self):
        with self.assertRaises(ValueError):
            stock.load('{"version": 3, "lots": []}')
