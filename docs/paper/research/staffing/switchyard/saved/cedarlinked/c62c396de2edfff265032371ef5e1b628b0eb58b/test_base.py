import unittest
from queue_view import describe, pending

class Queue(unittest.TestCase):
    def test_plain(self):
        self.assertEqual(describe('Dock', 'Seal'), 'Dock / Seal')
    def test_spacing(self):
        self.assertEqual(describe(' A', 'B '), ' A / B ')
    def test_empty(self):
        self.assertEqual(pending([]), [])
    def test_closed(self):
        self.assertEqual(pending([dict(lane='a', task='b', state='closed')]), [])
