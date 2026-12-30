import unittest
import bins
from bins import balances


class TestBins(unittest.TestCase):
    def test_receipts_and_unknown(self):
        events = [('in','A',2), ('in','A',1), ('adjust','A',7), ('in','a',9)]
        self.assertEqual(balances(events), {'A':3, 'a':9})

    def test_empty(self):
        self.assertEqual(balances([]), {})

    def test_received(self):
        events = [('in','A',2), ('adjust','A',7), ('in','a',9), ('in','A',1)]
        before = list(events)
        self.assertEqual(bins.received(events, 'A'), 3)
        self.assertEqual(bins.received(events, 'a'), 9)
        self.assertEqual(bins.received(events, 'missing'), 0)
        self.assertEqual(bins.received([], 'A'), 0)
        self.assertEqual(events, before)

    def test_audit_flags(self):
        events = [('in','A',13), ('in','A',12), ('adjust','A',99), ('in','LAB-1',50),
                  ('in','lab-1',13), ('in','XLAB-1',14), ('in','LAB',13), ('in','A',13)]
        before = list(events)
        self.assertEqual(bins.audit_flags(events),
                         [(i, 'count-again') for i in (0, 4, 5, 6, 7)])
        self.assertEqual(bins.audit_flags([]), [])
        self.assertEqual(events, before)
