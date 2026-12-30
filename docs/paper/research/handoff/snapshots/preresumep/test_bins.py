import unittest
from bins import audit_flags, balances, received


class TestBins(unittest.TestCase):
    def test_received(self):
        events = [('in','A',2), ('adjust','A',7), ('in','a',9), ('in','A',1)]
        before = list(events)
        self.assertEqual(received(events, 'A'), 3)
        self.assertEqual(received(events, 'a'), 9)
        self.assertEqual(received(events, 'missing'), 0)
        self.assertEqual(received([], 'A'), 0)
        self.assertEqual(events, before)

    def test_receipts_and_unknown(self):
        events = [('in','A',2), ('in','A',1), ('adjust','A',7), ('in','a',9)]
        self.assertEqual(balances(events), {'A':3, 'a':9})

    def test_empty(self):
        self.assertEqual(balances([]), {})

    def test_audit_flags(self):
        events = [('in','A',12), ('adjust','A',50), ('in','A',13), ('in','LAB-1',20), ('in','lab-1',14)]
        before = list(events)
        self.assertEqual(audit_flags(events), [(2, 'count-again'), (4, 'count-again')])
        self.assertEqual(events, before)

    def test_audit_flags_prefix_only_and_repeats(self):
        events = [('in','LAB',13), ('in','X-LAB-1',13), ('in','LAB-',99), ('in','LAB',13)]
        self.assertEqual(audit_flags(events), [(0, 'count-again'), (1, 'count-again'), (3, 'count-again')])
        self.assertEqual(audit_flags([]), [])
