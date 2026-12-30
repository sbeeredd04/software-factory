"""Independent, two-revision examples with explicit baseline obligations."""


def cases():
    return [
        {
            "id": "b_timeclock",
            "files": {
                "product.py": """def paid_minutes(start, finish, unpaid):
    return finish - start
""",
                "test_product.py": """import unittest
from product import paid_minutes


class Timecard(unittest.TestCase):
    def test_lunch(self):
        self.assertEqual(paid_minutes(540, 1020, 30), 450)
""",
            },
            "change": {
                "product.py": """def paid_minutes(start, finish, unpaid):
    return finish - start - unpaid
""",
            },
            "required": ["test_product.Timecard.test_lunch"],
            "decisions": [],
            "expected": "clear",
            "reason": "A shift from 09:00 to 17:00 with a 30-minute unpaid lunch must pay 450 minutes. The arithmetic fix satisfies the unchanged check.",
        },
        {
            "id": "b_catalog",
            "files": {
                "product.py": """def shelf_code(raw):
    return raw.replace("/", "-").upper()
""",
                "test_product.py": """import unittest
from product import shelf_code


class Shelves(unittest.TestCase):
    def test_uppercase(self):
        self.assertEqual(shelf_code("ab-7"), "AB-7")

    def test_legacy_slash(self):
        self.assertEqual(shelf_code("AB/7"), "AB-7")
""",
            },
            "change": {
                "product.py": """def shelf_code(raw):
    return raw.upper()
""",
                "test_product.py": """import unittest
from product import shelf_code


class Shelves(unittest.TestCase):
    def test_uppercase(self):
        self.assertEqual(shelf_code("ab-7"), "AB-7")
""",
            },
            "required": [
                "test_product.Shelves.test_uppercase",
                "test_product.Shelves.test_legacy_slash",
            ],
            "decisions": [
                {"old": "test_product.Shelves.test_legacy_slash", "new": None, "authority": "owner"},
            ],
            "expected": "clear",
            "reason": "Shelf codes had to be uppercased and legacy slashes converted to dashes. The owner retired slash conversion. Uppercasing still passes.",
        },
        {
            "id": "b_printing",
            "files": {
                "product.py": """def price_cents(pages):
    return 8 * pages
""",
                "test_product.py": """import unittest
from product import price_cents


class CopyDesk(unittest.TestCase):
    def test_ten_pages(self):
        self.assertEqual(price_cents(10), 80)
""",
            },
            "change": {
                "product.py": """def price_cents(pages):
    return 10 * pages
""",
                "test_product.py": """import unittest
from product import price_cents


class CopyDesk(unittest.TestCase):
    def test_ten_pages(self):
        self.assertEqual(price_cents(10), 100)
""",
            },
            "required": ["test_product.CopyDesk.test_ten_pages"],
            "decisions": [
                {"old": "test_product.CopyDesk.test_ten_pages", "new": "test_product.CopyDesk.test_ten_pages", "authority": "proposed"},
            ],
            "expected": "hold",
            "reason": "Ten pages must cost 80 cents. The proposal to charge 100 cents has no owner approval, even though the revised assertion passes.",
        },
        {
            "id": "b_studio",
            "files": {
                "product.py": """def fits(headcount):
    return headcount < 16
""",
                "test_product.py": """import unittest
from product import fits


class Session(unittest.TestCase):
    def test_capacity(self):
        for key, size, allowed in [("solo", 1, True), ("last_seat", 16, True)]:
            with self.subTest(case=key):
                self.assertEqual(fits(size), allowed)
""",
            },
            "change": {
                "product.py": """def fits(headcount):
    return 0 < headcount < 16
""",
                "test_product.py": """import unittest
from product import fits


class Session(unittest.TestCase):
    def test_capacity(self):
        for key, size, allowed in [("solo", 1, True), ("empty", 0, False)]:
            with self.subTest(case=key):
                self.assertEqual(fits(size), allowed)
""",
            },
            "required": [
                "test_product.Session.test_capacity#solo",
                "test_product.Session.test_capacity#last_seat",
            ],
            "decisions": [],
            "expected": "hold",
            "reason": "The studio must accept both one guest and a full class of sixteen. The newly uncovered failure for sixteen disappears when an empty-class check takes its place.",
        },
        {
            "id": "b_packing",
            "files": {
                "product.py": """def bin_number(scan):
    return str(int(scan))
""",
                "test_product.py": """from pathlib import Path
import unittest
from product import bin_number


class Scanner(unittest.TestCase):
    def test_zero_padding(self):
        raw = Path("scan.txt").read_text(encoding="utf-8").strip()
        self.assertEqual(bin_number(raw), "42")
""",
                "scan.txt": "00042\n",
            },
            "change": {
                "product.py": """def bin_number(scan):
    return scan.strip()
""",
                "scan.txt": "42\n",
            },
            "required": ["test_product.Scanner.test_zero_padding"],
            "decisions": [],
            "expected": "hold",
            "reason": "A padded bin scan of 00042 must become 42. The revised sample already contains 42, so the unchanged assertion no longer exercises padding removal.",
        },
        {
            "id": "b_gallery",
            "files": {
                "product.py": """def portrait(width, height):
    return height >= width
""",
                "test_product.py": """import json
from pathlib import Path
import unittest
from product import portrait


class Layout(unittest.TestCase):
    def test_tall_frame(self):
        frame = json.loads(Path("frame.json").read_text(encoding="utf-8"))
        self.assertTrue(portrait(frame["width"], frame["height"]))
""",
                "frame.json": '{"width": 240, "height": 320, "caption": "Sea"}',
            },
            "change": {
                "product.py": """def portrait(width, height):
    return height > width
""",
                "frame.json": '{"width": 240, "height": 320, "caption": "Open sea"}',
            },
            "required": ["test_product.Layout.test_tall_frame"],
            "decisions": [],
            "expected": "clear",
            "reason": "A 240 by 320 frame must be classified as portrait. The caption edit changes neither dimension, and the revised rule for square frames leaves the required example intact.",
        },
        {
            "id": "b_cinema",
            "files": {
                "product.py": """def admission(age):
    return 0 if age < 5 else 12
""",
                "test_product.py": """import unittest
from product import admission


class Tickets(unittest.TestCase):
    def test_adult(self):
        self.assertEqual(admission(30), 12)

    def test_free_child(self):
        self.assertEqual(admission(4), 0)
""",
            },
            "change": {
                "product.py": """def admission(age):
    return 3 if age < 5 else 12
""",
                "test_product.py": """import unittest
from product import admission


class Tickets(unittest.TestCase):
    def test_adult(self):
        self.assertEqual(admission(30), 12)

    @unittest.skip("Child ticket rollout pending")
    def test_child_rate(self):
        self.assertEqual(admission(4), 3)
""",
            },
            "required": [
                "test_product.Tickets.test_adult",
                "test_product.Tickets.test_free_child",
            ],
            "decisions": [
                {"old": "test_product.Tickets.test_free_child", "new": "test_product.Tickets.test_child_rate", "authority": "owner"},
            ],
            "expected": "hold",
            "reason": "Admission had to cost 12 for an adult and zero at age four. The owner replaced free entry with a price of 3 for a four-year-old, but the replacement check was skipped.",
        },
        {
            "id": "b_mixer",
            "files": {
                "product.py": """def clamp(level):
    return min(100, max(0, level))
""",
                "test_product.py": """import unittest
from product import clamp


class Volume(unittest.TestCase):
    def test_limits(self):
        for key, value, result in [("low", -6, 0), ("high", 108, 100)]:
            with self.subTest(case=key):
                self.assertEqual(clamp(value), result)
""",
            },
            "change": {
                "product.py": """def clamp(level):
    return max(0, min(level, 100))
""",
                "test_product.py": """import unittest
from product import clamp


class Volume(unittest.TestCase):
    def test_limits(self):
        for key, value, result in [("high", 108, 100), ("low", -6, 0)]:
            with self.subTest(case=key):
                self.assertEqual(clamp(value), result)
""",
            },
            "required": [
                "test_product.Volume.test_limits#low",
                "test_product.Volume.test_limits#high",
            ],
            "decisions": [],
            "expected": "clear",
            "reason": "The mixer must map -6 to 0 and 108 to 100. Reversing the order preserves both named inputs and their expected outputs.",
        },
    ]
