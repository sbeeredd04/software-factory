import unittest
import atlas


class Original(unittest.TestCase):
    def test_empty(self):
        self.assertEqual(atlas.inventory([]), {})
        self.assertEqual(atlas.tickets([]), [])

    def test_postings(self):
        rows = [('X','a',2), ('Z','a',4), ('X','b',3)]
        self.assertEqual(atlas.inventory(rows), {'X':5, 'Z':4})
        self.assertEqual(atlas.tickets(rows), ['a','a','b'])
