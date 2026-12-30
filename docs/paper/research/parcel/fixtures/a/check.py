import unittest

from app import route


class ParcelReport(unittest.TestCase):
    def test_latest(self):
        data = [('P7', 'WEST', 2), ('P7', 'EAST', 1), ('P7', 'EAST', 10)]
        original = data.copy()
        report = route(data)
        self.assertEqual(report['latest'], {'P7': 'EAST'})
        self.assertEqual(data, original)

    def test_counts(self):
        data = [('Q2', 'SOUTH', 3), ('Q2', 'SOUTH', 1), ('Q2', 'SOUTH', 1)]
        original = data.copy()
        report = route(data)
        self.assertEqual(report['counts'], {'SOUTH': 2})
        self.assertEqual(data, original)


if __name__ == "__main__":
    unittest.main()
