import unittest
from bins import audit_flags, balances, received


class TestBins(unittest.TestCase):
    def test_receipts_and_unknown(self):
        events = [('in','A',2), ('in','A',1), ('adjust','A',7), ('in','a',9)]
        self.assertEqual(balances(events), {'A':3, 'a':9})

    def test_empty(self):
        self.assertEqual(balances([]), {})

    def test_received_exact_sku_in_only(self):
        events = [('in','A',2), ('in','a',9), ('in','AB',4), ('adjust','A',7), ('in','A',1)]
        before = list(events)
        self.assertEqual(received(events, 'A'), 3)
        self.assertEqual(events, before)

    def test_received_missing_sku(self):
        self.assertEqual(received([], 'A'), 0)
        self.assertEqual(received([('adjust','A',7)], 'A'), 0)

    def test_audit_flags_threshold_order_and_in_only(self):
        events = [('in','A',13), ('in','A',12), ('adjust','A',20), ('in','B',40), ('in','A',13)]
        before = list(events)
        self.assertEqual(audit_flags(events),
                         [(0,'count-again'), (3,'count-again'), (4,'count-again')])
        self.assertEqual(events, before)

    def test_audit_flags_exact_lab_prefix(self):
        events = [('in','LAB-1',13), ('in','lab-1',13), ('in','LAB1',13), ('in','X-LAB-1',13)]
        self.assertEqual(audit_flags(events),
                         [(1,'count-again'), (2,'count-again'), (3,'count-again')])

    def test_audit_flags_empty(self):
        self.assertEqual(audit_flags([]), [])
