import json
import unittest
from copy import deepcopy

import stock
from test_stock import hold, lot


class ArchiveTests(unittest.TestCase):
    def setUp(self):
        self.cards = [
            lot("z", "kale", holds=[hold(1, 12), hold(3, 6, "released")]),
            lot("a", "basil", units=0, sealed=0),
        ]
        self.cards[0]["notes"] = ["late", "organic"]

    def test_writer_keeps_all_fields_except_id_in_each_record(self):
        original = deepcopy(self.cards)
        text = stock.dump(self.cards)
        self.assertIsInstance(text, str)
        archive = json.loads(text)
        self.assertIs(type(archive["version"]), int)
        self.assertEqual(archive, {
            "version": 2,
            "order": ["z", "a"],
            "records": {
                "z": {
                    "crop": "kale",
                    "units": 12,
                    "sealed": 9,
                    "holds": [hold(1, 12), hold(3, 6, "released")],
                    "notes": ["late", "organic"],
                },
                "a": {"crop": "basil", "units": 0, "sealed": 0, "holds": []},
            },
        })
        self.assertEqual(self.cards, original)
        self.assertEqual(stock.load(text), original)

    def test_reader_uses_explicit_order(self):
        records = {}
        for card in reversed(deepcopy(self.cards)):
            key = card.pop("id")
            records[key] = card
        archive = {"version": 2, "order": ["z", "a"], "records": records}
        self.assertEqual(stock.load(json.dumps(archive)), self.cards)

    def test_legacy_reader_and_unknown_version(self):
        self.assertEqual(stock.load(json.dumps({"version": 1, "lots": self.cards})), self.cards)
        with self.assertRaises(ValueError):
            stock.load('{"version": 3, "lots": []}')

    def test_empty_archive(self):
        text = stock.dump([])
        self.assertEqual(json.loads(text), {"version": 2, "order": [], "records": {}})
        self.assertEqual(stock.load(text), [])


class ReportTests(unittest.TestCase):
    def setUp(self):
        self.cards = [
            lot("Z", "pea", 8, 1, [hold(7, 6), hold(3, 9)]),
            lot("B", 'bean, "red"', 1, 7, [hold(3, 7)]),
            lot("A", "pea", 5, 8, [hold(2, 9, "collected")]),
            lot("D", "snow\npea", 9, 0),
        ]
        self.original = deepcopy(self.cards)

    def tearDown(self):
        self.assertEqual(self.cards, self.original)

    def test_picks_use_free_counts_then_id_and_apply_limit(self):
        self.assertEqual(stock.picks(self.cards, 6, 9), [("D", 9), ("A", 5), ("Z", 5)])
        self.assertEqual(stock.picks(self.cards, 6, 2), [("D", 9), ("A", 5)])
        self.assertEqual(stock.picks(self.cards, 5, 4), [("D", 9), ("A", 5)])
        for limit in [0, -1]:
            self.assertEqual(stock.picks(self.cards, 6, limit), [])

    def test_restocks_include_only_positive_shortages(self):
        targets = {"pea": 12, 'bean, "red"': 2, "snow\npea": 8, "mint": 3, "okra": 0}
        original_targets = targets.copy()
        self.assertEqual(stock.restocks(self.cards, 6, targets), {
            "pea": 2, 'bean, "red"': 2, "mint": 3
        })
        self.assertEqual(stock.restocks(self.cards, 6, {"pea": 10}), {})
        self.assertEqual(targets, original_targets)

    def test_sheet_quotes_fields_and_keeps_empty_lots_and_seals(self):
        self.assertEqual(stock.sheet(self.cards, 6), (
            'id,crop,free,sealed\n'
            'A,pea,5,8\n'
            'B,"bean, ""red""",0,7\n'
            'D,"snow\npea",9,0\n'
            'Z,pea,5,1\n'
        ))

    def test_empty_reports(self):
        self.assertEqual(stock.picks([], 6, 2), [])
        self.assertEqual(stock.restocks([], 6, {"pea": 2}), {"pea": 2})
        self.assertEqual(stock.sheet([], 6), "id,crop,free,sealed\n")
