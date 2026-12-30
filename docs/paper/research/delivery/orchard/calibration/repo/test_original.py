import unittest
import location


class TestDesk(unittest.TestCase):
    def test_available(self):
        self.assertEqual(location.available([3,5,1,1], [5]), [1,3])
