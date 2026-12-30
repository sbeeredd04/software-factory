import unittest

from app import route


class ParcelReport(unittest.TestCase):
    def test_by_zone(self):
        data = [('Z8', ' east ', 4), ('Z8', 'EAST', 2)]
        original = data.copy()
        report = route(data)
        self.assertEqual(report['by_zone'], {'EAST': 6})
        self.assertEqual(data, original)

    def test_by_parcel(self):
        data = [(' K4 ', 'N', 3), ('k4', 'N', 5)]
        original = data.copy()
        report = route(data)
        self.assertEqual(report['by_parcel'], {'K4': 8})
        self.assertEqual(data, original)


if __name__ == "__main__":
    unittest.main()
