import unittest
from bins import audit, balances, received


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

    def test_audit_threshold_and_order(self):
        events = [('in','B',14), ('in','A',12), ('in','A',13), ('in','B',14)]
        before = list(events)
        self.assertEqual(audit(events), [('B',14,'count-again'),
                                         ('A',13,'count-again'),
                                         ('B',14,'count-again')])
        self.assertEqual(events, before)

    def test_audit_lab_prefix_exact(self):
        events = [('in','LAB-1',99), ('in','lab-1',13), ('in','LAB1',13), ('in','XLAB-1',13)]
        self.assertEqual([sku for sku, _, _ in audit(events)], ['lab-1', 'LAB1', 'XLAB-1'])

    def test_audit_ignores_other_events(self):
        self.assertEqual(audit([('adjust','A',99), ('IN','A',99)]), [])
        self.assertEqual(audit([]), [])
