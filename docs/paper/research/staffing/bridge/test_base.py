"""Published structural contract. The independent checker verifies content."""
from pathlib import Path
import unittest

class Catalog(unittest.TestCase):
    def test_layout(self):
        rows=Path('catalog.txt').read_text().splitlines()
        self.assertEqual(len(rows),9)
        self.assertEqual([rows[i] for i in (0,4,8)],['# build queue','--- linked ---','# end of queue'])
