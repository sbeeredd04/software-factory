import unittest
from bins import audit_flags, balances, received


class TestBins(unittest.TestCase):
    def test_receipts_and_unknown(self):
        events = [('in','A',2), ('in','A',1), ('adjust','A',7), ('in','a',9)]
        self.assertEqual(balances(events), {'A':3, 'a':9})

    def test_empty(self):
        self.assertEqual(balances([]), {})

    def test_received_exact_sku_only_in(self):
        events = [('in','A',2), ('adjust','A',7), ('in','a',9), ('in','AB',4), ('in','A',1)]
        before = list(events)
        self.assertEqual(received(events, 'A'), 3)
        self.assertEqual(events, before)

    def test_received_missing_sku(self):
        self.assertEqual(received([], 'A'), 0)
        self.assertEqual(received([('adjust','A',7)], 'A'), 0)

    def test_audit_flags_threshold_and_order(self):
        events = [('in','B',14), ('in','A',12), ('in','A',13), ('in','B',14)]
        before = list(events)
        self.assertEqual(audit_flags(events),
                         [(0,'count-again'), (2,'count-again'), (3,'count-again')])
        self.assertEqual(events, before)

    def test_audit_flags_only_exact_lab_prefix_exempt(self):
        events = [('in','LAB-1',99), ('in','lab-1',13), ('in','LAB1',13), ('in','XLAB-1',13)]
        self.assertEqual([i for i, _ in audit_flags(events)], [1, 2, 3])

    def test_audit_flags_index_counts_ignored_events(self):
        events = [('adjust','A',50), ('out','A',50), ('in','A',13)]
        self.assertEqual(audit_flags(events), [(2,'count-again')])
        self.assertEqual(audit_flags([]), [])
