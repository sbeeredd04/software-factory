import unittest
from queue_view import pending


class Pending(unittest.TestCase):
    def test_close_and_reopen_preserve_first_position(self):
        rows = [
            dict(lane='A', task='Seal', state='open'),
            dict(lane='A', task='Label', state='open'),
            dict(lane='A', task='Seal', state='closed'),
        ]
        self.assertEqual(pending(rows), ['Label'])
        rows.append(dict(lane='A', task='Seal', state='open'))
        self.assertEqual(pending(rows), ['Seal', 'Label'])

    def test_equal_tasks_in_distinct_lanes(self):
        rows = [
            dict(lane='A', task='Seal', state='open'),
            dict(lane='a', task='Seal', state='open'),
            dict(lane=' A', task='Seal', state='open'),
            dict(lane='A', task='Seal', state='blocked'),
        ]
        self.assertEqual(pending(rows), ['Seal', 'Seal'])

    def test_exact_tasks_and_states_without_mutation(self):
        rows = [
            dict(lane='A', task='Seal', state='closed'),
            dict(lane='A', task='seal', state='open'),
            dict(lane='A', task='Seal ', state='open'),
            dict(lane='A', task='Seal', state='open'),
            dict(lane='A', task='seal', state='open'),
            dict(lane='A', task='Label', state='Open'),
        ]
        original = [row.copy() for row in rows]
        self.assertEqual(pending(rows), ['Seal', 'seal', 'Seal '])
        self.assertEqual(rows, original)
