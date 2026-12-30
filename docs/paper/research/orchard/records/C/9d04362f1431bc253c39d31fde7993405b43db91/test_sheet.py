import unittest
from copy import deepcopy

import stock
from test_stock import hold, lot


class SheetTests(unittest.TestCase):
    def test_sheet_sorts_and_quotes_fields_and_shows_both_counts(self):
        cards = [
            lot('Q"2', "red,\nblue", 11, 2, [hold(4, 6), hold(3, 8)]),
            lot("D", "pea", 0, 9),
            lot("A,1", "bean", 5, 1, [hold(7, 9)]),
        ]
        original = deepcopy(cards)
        self.assertEqual(
            stock.sheet(cards, 6),
            'id,crop,free,sealed\n'
            '"A,1",bean,0,1\n'
            'D,pea,0,9\n'
            '"Q""2","red,\nblue",8,2\n',
        )
        self.assertEqual(cards, original)

    def test_empty_sheet_is_just_the_header(self):
        self.assertEqual(stock.sheet([], 6), "id,crop,free,sealed\n")
