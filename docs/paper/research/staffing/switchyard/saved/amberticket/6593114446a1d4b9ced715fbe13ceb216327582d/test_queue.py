import unittest
from queue_view import pending


class PendingTests(unittest.TestCase):
    def test_close_only_affects_the_exact_lane_and_task(self):
        rows = [
            dict(lane='A', task='box', state='open'),
            dict(lane='a', task='box', state='open'),
            dict(lane=' A', task='box', state='open'),
            dict(lane='A', task='Box', state='open'),
            dict(lane='A', task='box ', state='open'),
            dict(lane='A', task='box', state='closed'),
        ]
        original = [row.copy() for row in rows]
        self.assertEqual(pending(rows), ['box', 'box', 'Box', 'box '])
        self.assertEqual(rows, original)

    def test_reopening_keeps_first_position_without_duplicates(self):
        rows = [
            dict(lane='A', task='ship', state='closed'),
            dict(lane='A', task='seal', state='open'),
            dict(lane='A', task='seal', state='closed'),
            dict(lane='A', task='pack', state='open'),
            dict(lane='A', task='seal', state='open'),
            dict(lane='A', task='seal', state='open'),
            dict(lane='A', task='ship', state='open'),
        ]
        self.assertEqual(pending(rows), ['ship', 'seal', 'pack'])

    def test_only_exact_open_counts(self):
        rows = [
            dict(lane='B', task='wrap', state='open'),
            dict(lane='B', task='wrap', state='Open'),
            dict(lane='B', task='scan', state='open '),
        ]
        self.assertEqual(pending(rows), [])
