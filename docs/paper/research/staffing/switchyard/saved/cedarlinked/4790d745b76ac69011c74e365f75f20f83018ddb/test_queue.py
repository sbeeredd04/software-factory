import unittest
from queue_view import pending


class Pending(unittest.TestCase):
    def test_close_only_affects_its_lane(self):
        rows = [
            dict(lane='a', task='seal', state='open'),
            dict(lane='b', task='seal', state='open'),
            dict(lane='a', task='seal', state='closed'),
        ]
        self.assertEqual(pending(rows), ['seal'])

    def test_reopening_preserves_first_position_and_repeats_do_not_duplicate(self):
        rows = [
            dict(lane='a', task='pack', state='open'),
            dict(lane='a', task='pack', state='closed'),
            dict(lane='a', task='ship', state='open'),
            dict(lane='a', task='pack', state='open'),
            dict(lane='a', task='ship', state='open'),
        ]
        original = [row.copy() for row in rows]
        self.assertEqual(pending(rows), ['pack', 'ship'])
        self.assertEqual(rows, original)

    def test_identity_and_open_state_are_exact(self):
        rows = [
            dict(lane='A', task='seal', state='open'),
            dict(lane='a', task='seal', state='open'),
            dict(lane='A ', task='seal', state='open'),
            dict(lane='A', task='Seal', state='open'),
            dict(lane='A', task='seal ', state='open'),
            dict(lane='A', task='seal', state='Open'),
        ]
        self.assertEqual(pending(rows), ['seal', 'seal', 'Seal', 'seal '])
