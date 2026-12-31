import unittest

from atlas import ATLAS
from guide import GUIDE
from pocket import POCKET
from reports import report
from review import REVIEW
from wrap import WRAP


class PrintOrder(unittest.TestCase):
    def test_materials(self):
        formats = {"atlas": ATLAS, "guide": GUIDE, "pocket": POCKET, "review": REVIEW}
        for product, pages in formats.items():
            for copies in (1, 3, 5, 11, 40):
                sheets = ((pages + WRAP + 9) // 10) * copies
                expected = {"sheets": sheets, "cost": sheets * 7, "crates": (sheets + 4) // 5}
                for name, value in expected.items():
                    with self.subTest(product=product, copies=copies, report=name):
                        self.assertEqual(report(product, name, copies), value)
