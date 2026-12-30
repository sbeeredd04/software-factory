import unittest
from bins import audit_flags, balances, received


class TestBins(unittest.TestCase):
    def test_receipts_and_unknown(self):
        events = [('in','A',2), ('in','A',1), ('adjust','A',7), ('in','a',9)]
        self.assertEqual(balances(events), {'A':3, 'a':9})

    def test_empty(self):
        self.assertEqual(balances([]), {})


class TestReceived(unittest.TestCase):
    def test_exact_sku_receipts_only(self):
        events = [('in','A',2), ('in','A',1), ('adjust','A',7), ('in','a',9)]
        before = list(events)
        self.assertEqual(received(events, 'A'), 3)
        self.assertEqual(received(events, 'a'), 9)
        self.assertEqual(events, before)

    def test_missing_sku_is_zero(self):
        self.assertEqual(received([], 'A'), 0)
        self.assertEqual(received([('adjust','A',7)], 'A'), 0)


class TestAuditFlags(unittest.TestCase):
    def test_threshold_lab_prefix_and_index(self):
        events = [('in','A',13), ('in','A',12), ('adjust','A',20), ('in','LAB-1',50), ('in','lab-1',14)]
        before = list(events)
        self.assertEqual(audit_flags(events), [(0, 'count-again'), (4, 'count-again')])
        self.assertEqual(events, before)

    def test_only_the_exact_prefix_is_exempt(self):
        events = [('in','LAB',13), ('in','X-LAB-1',13), ('in','LAB-',13)]
        self.assertEqual(audit_flags(events), [(0, 'count-again'), (1, 'count-again')])

    def test_empty(self):
        self.assertEqual(audit_flags([]), [])
