import unittest
import channel


class Original(unittest.TestCase):
    def test_free(self):
        self.assertEqual(channel.free([4, 2, 4, 3], [3]), [2, 4])
