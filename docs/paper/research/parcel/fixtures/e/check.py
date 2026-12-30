import unittest

from app import route


class ParcelReport(unittest.TestCase):
    def test_bill(self):
        data = [('T3', 120, False), ('T3', 120, False), ('T3', 20, True)]
        original = data.copy()
        report = route(data)
        self.assertEqual(report['bill'], {'T3': 240})
        self.assertEqual(data, original)

    def test_rows(self):
        data = [('L9', 30, False), ('L9', 0, False), ('L9', 0, False)]
        original = data.copy()
        report = route(data)
        self.assertEqual(report['rows'], [('L9', 0), ('L9', 0), ('L9', 30)])
        self.assertEqual(data, original)


if __name__ == "__main__":
    unittest.main()
