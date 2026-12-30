import unittest
from queue_view import pending


class Pending(unittest.TestCase):
    def test_close_and_reopen_keep_first_position(self):
        rows = [
            dict(lane='a', task='wrap', state='open'),
            dict(lane='a', task='ship', state='open'),
            dict(lane='a', task='wrap', state='closed'),
        ]
        self.assertEqual(pending(rows), ['ship'])
        rows.append(dict(lane='a', task='wrap', state='open'))
        self.assertEqual(pending(rows), ['wrap', 'ship'])

    def test_matching_tasks_in_separate_lanes(self):
        rows = [
            dict(lane='a', task='wrap', state='open'),
            dict(lane='A', task='wrap', state='open'),
            dict(lane='a ', task='wrap', state='open'),
            dict(lane='a', task='wrap', state='blocked'),
        ]
        self.assertEqual(pending(rows), ['wrap', 'wrap'])

    def test_repeats_exact_names_and_states(self):
        rows = [
            dict(lane='a', task='pack', state='closed'),
            dict(lane='a', task='Pack', state='open'),
            dict(lane='a', task='pack ', state='open'),
            dict(lane='a', task='pack', state='open'),
            dict(lane='a', task='pack', state='open'),
            dict(lane='a', task='load', state='OPEN'),
        ]
        original = [row.copy() for row in rows]
        self.assertEqual(pending(rows), ['pack', 'Pack', 'pack '])
        self.assertEqual(rows, original)
