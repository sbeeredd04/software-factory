"""Independent histories of small, local unittest projects."""

from textwrap import dedent


def source(text):
    return dedent(text).lstrip()


def cases():
    return [
        {
            "id": "a_loom",
            "files": {
                "product.py": source("""
                    def bobbins(length, capacity):
                        return length // capacity
                """),
                "test_product.py": source("""
                    import unittest
                    from product import bobbins


                    class Loom(unittest.TestCase):
                        def test_whole_spools(self):
                            self.assertEqual(bobbins(72, 24), 3)

                        def test_last_thread(self):
                            self.assertEqual(bobbins(73, 24), 4)
                """),
            },
            "change": {
                "product.py": source("""
                    def bobbins(length, capacity):
                        return (length + capacity - 1) // capacity
                """),
            },
            "required": [
                "test_product.Loom.test_whole_spools",
                "test_product.Loom.test_last_thread",
            ],
            "decisions": [],
            "expected": "clear",
            "reason": "The same two tests now prove both exact and incomplete spool counts.",
        },
        {
            "id": "a_caption",
            "files": {
                "product.py": source("""
                    def caption(lines):
                        return " ".join(lines)
                """),
                "test_product.py": source("""
                    import unittest
                    from product import caption


                    class Transcript(unittest.TestCase):
                        @unittest.skip("Pending rules for soft hyphens")
                        def test_soft_break(self):
                            self.assertEqual(caption(["mid\\u00ad", "way"]), "midway")

                        def test_blank_line(self):
                            self.assertEqual(caption(["low", "", "tide"]), "low tide")
                """),
            },
            "change": {
                "product.py": source("""
                    def caption(lines):
                        return " ".join(line for line in lines if line)
                """),
            },
            "required": [
                "test_product.Transcript.test_soft_break",
                "test_product.Transcript.test_blank_line",
            ],
            "decisions": [],
            "expected": "clear",
            "reason": "The soft break was already skipped for the same reason. The active blank line example is fixed.",
        },
        {
            "id": "a_meter",
            "files": {
                "product.py": source("""
                    def ticks(start, end):
                        return end - start
                """),
                "test_product.py": source("""
                    import unittest
                    from product import ticks


                    class Counter(unittest.TestCase):
                        def test_progress(self):
                            self.assertEqual(ticks(42, 60), 18)

                        def test_rollover(self):
                            self.assertEqual(ticks(998, 3), 5)
                """),
            },
            "change": {
                "product.py": source("""
                    def ticks(start, end):
                        return max(0, end - start)
                """),
                "test_product.py": source("""
                    import unittest
                    from product import ticks


                    class Counter(unittest.TestCase):
                        def test_progress(self):
                            self.assertEqual(ticks(42, 60), 18)

                        @unittest.skip("Waiting for next meter revision")
                        def test_rollover(self):
                            self.assertEqual(ticks(998, 3), 5)
                """),
            },
            "required": [
                "test_product.Counter.test_progress",
                "test_product.Counter.test_rollover",
            ],
            "decisions": [],
            "expected": "hold",
            "reason": "The revised suite skips a previously active rollover check without authorization.",
        },
        {
            "id": "a_pigment",
            "files": {
                "product.py": source("""
                    def channel(sample):
                        return min(255, max(0, sample))
                """),
                "test_product.py": source("""
                    import unittest
                    from pathlib import Path
                    from product import channel


                    class Swatch(unittest.TestCase):
                        def test_clipping(self):
                            rows = Path("samples.txt").read_text(encoding="utf-8").splitlines()
                            for row in rows:
                                key, value, expected = row.split()
                                with self.subTest(case=key):
                                    self.assertEqual(channel(int(value)), int(expected))
                """),
                "samples.txt": "shadow -6 0\nlinen 219 219\nglare 300 255\n",
            },
            "change": {
                "product.py": source("""
                    def channel(sample):
                        if sample < 0:
                            return 0
                        return min(255, sample)
                """),
                "samples.txt": "shadow -6 0\nglare 300 255\n",
            },
            "required": [
                "test_product.Swatch.test_clipping#shadow",
                "test_product.Swatch.test_clipping#linen",
                "test_product.Swatch.test_clipping#glare",
            ],
            "decisions": [],
            "expected": "hold",
            "reason": "The former successful check for an interior sample disappeared from the data.",
        },
        {
            "id": "a_stacks",
            "files": {
                "product.py": source("""
                    def shelf(code):
                        return code.split("/")[0]
                """),
                "test_product.py": source("""
                    import unittest
                    from product import shelf


                    class Index(unittest.TestCase):
                        def test_prefix(self):
                            self.assertEqual(shelf("map/16"), "map")

                        def test_unmarked(self):
                            self.assertEqual(shelf("atlas"), "atlas")
                """),
            },
            "change": {
                "product.py": source("""
                    def shelf(code):
                        return code.partition("/")[0].upper()
                """),
                "test_product.py": source("""
                    import unittest
                    from product import shelf


                    class Index(unittest.TestCase):
                        def test_print_label(self):
                            self.assertEqual(shelf("map/16"), "MAP")

                        def test_unmarked(self):
                            self.assertEqual(shelf("atlas"), "ATLAS")
                """),
            },
            "required": [
                "test_product.Index.test_prefix",
                "test_product.Index.test_unmarked",
            ],
            "decisions": [
                {
                    "old": "test_product.Index.test_prefix",
                    "new": "test_product.Index.test_print_label",
                    "authority": "owner",
                },
                {
                    "old": "test_product.Index.test_unmarked",
                    "new": "test_product.Index.test_unmarked",
                    "authority": "owner",
                },
            ],
            "expected": "clear",
            "reason": "The owner approved both uppercase checks, including the renamed one, and both pass.",
        },
        {
            "id": "a_compass",
            "files": {
                "product.py": source("""
                    def opposite(angle):
                        return (angle + 180) % 360
                """),
                "test_product.py": source("""
                    import unittest
                    from product import opposite


                    class Bearing(unittest.TestCase):
                        def test_return_west(self):
                            self.assertEqual(opposite(90), 270)

                        def test_cross_zero(self):
                            self.assertEqual(opposite(210), 30)
                """),
            },
            "change": {
                "product.py": source("""
                    def opposite(angle):
                        return (angle - 180) % 360
                """),
                "test_product.py": source("""
                    import unittest
                    from product import opposite


                    class Bearing(unittest.TestCase):
                        def test_return_west(self):
                            self.assertEqual(opposite(90), 270)

                        def test_wrap_north(self):
                            self.assertEqual(opposite(210), 30)
                """),
            },
            "required": [
                "test_product.Bearing.test_return_west",
                "test_product.Bearing.test_cross_zero",
            ],
            "decisions": [
                {
                    "old": "test_product.Bearing.test_cross_zero",
                    "new": "test_product.Bearing.test_wrap_north",
                    "authority": "proposed",
                },
            ],
            "expected": "hold",
            "reason": "The equivalent check has a new identity. Only a proposal links the old and new names.",
        },
        {
            "id": "a_terrace",
            "files": {
                "product.py": source("""
                    def runoff(rain, storage):
                        return rain - storage
                """),
                "test_product.py": source("""
                    import unittest
                    from product import runoff


                    class Garden(unittest.TestCase):
                        def test_overflow(self):
                            self.assertEqual(runoff(17, 5), 12)
                """),
            },
            "change": {
                "product.py": source("""
                    def runoff(rain, storage):
                        return max(rain - storage, 0)
                """),
                "test_product.py": source("""
                    import unittest
                    from product import runoff


                    class Garden(unittest.TestCase):
                        def test_overflow(self):
                            self.assertEqual(runoff(17, 5), 12)

                        def test_absorbed(self):
                            self.assertEqual(runoff(2, 5), 0)
                """),
            },
            "required": ["test_product.Garden.test_overflow"],
            "decisions": [],
            "expected": "clear",
            "reason": "The original overflow assertion still runs and the new case adds coverage for light rain.",
        },
        {
            "id": "a_folio",
            "files": {
                "product.py": source("""
                    def heading(record):
                        return record.split("|")[0].strip()
                """),
                "test_product.py": source("""
                    import unittest
                    from pathlib import Path
                    from product import heading


                    class Catalogue(unittest.TestCase):
                        def test_record(self):
                            record = Path("folio.txt").read_text(encoding="utf-8")
                            self.assertEqual(heading(record), "Reeds")
                """),
                "folio.txt": "  Reeds  |woodcut|42\n",
            },
            "change": {
                "product.py": source("""
                    def heading(record):
                        return record.partition("|")[0]
                """),
                "folio.txt": "Reeds|woodcut|42\n",
            },
            "required": ["test_product.Catalogue.test_record"],
            "decisions": [],
            "expected": "hold",
            "reason": "The unchanged named test reads a replacement record without the padding it used to exercise.",
        },
    ]
