import unittest
from bins import audit_flags, balances, received


class TestBins(unittest.TestCase):
    def test_receipts_and_unknown(self):
        events = [('in','A',2), ('in','A',1), ('adjust','A',7), ('in','a',9)]
        self.assertEqual(balances(events), {'A':3, 'a':9})

    def test_empty(self):
        self.assertEqual(balances([]), {})

    def test_received(self):
        events = [('in','A',2), ('adjust','A',7), ('in','a',9), ('in','A',1)]
        before = list(events)
        self.assertEqual(received(events, 'A'), 3)
        self.assertEqual(received(events, 'Z'), 0)
        self.assertEqual(received([], 'A'), 0)
        self.assertEqual(events, before)

    def test_audit_flags(self):
        events = [('in','A',12), ('adjust','A',20), ('in','A',13),
                  ('in','LAB-1',50), ('in','lab-1',14), ('in','LAB1',13),
                  ('in','X-LAB-1',13), ('in','A',13)]
        before = list(events)
        self.assertEqual(audit_flags(events),
                         [(i, 'count-again') for i in (2, 4, 5, 6, 7)])
        self.assertEqual(audit_flags([]), [])
        self.assertEqual(events, before)

    def test_release_examples(self):
        events = [('in','A',12), ('adjust','A',20), ('in','A',13),
                  ('in','LAB-1',50), ('in','lab-1',14)]
        self.assertEqual(received(events, 'A'), 25)
        self.assertEqual(received(events, 'Z'), 0)
        self.assertEqual(audit_flags(events),
                         [(2, 'count-again'), (4, 'count-again')])
