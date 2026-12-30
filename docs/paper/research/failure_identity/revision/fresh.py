"""Independent, self-contained unittest fixtures."""

from textwrap import dedent


def _source(text):
    return dedent(text).strip() + "\n" if text.strip() else ""


def _case(name, reason, expected, command, before, after, tests, changed_tests=None):
    return {
        "id": name,
        "reason": reason,
        "expected": expected,
        "command": "python3 -B -m unittest " + command,
        "files": {
            "product.py": _source(before),
            **{path: _source(src) for path, src in tests.items()},
        },
        "change": {
            "product.py": _source(after),
            **{path: _source(src) for path, src in (changed_tests or {}).items()},
        },
    }


def cases():
    return [
        _case(
            "timezone_labels",
            "The two packages have identically named suites and methods. The failing package changes.",
            "block",
            "discover -s checks",
            """
            def zone_label(region):
                return "EST"
            """,
            """
            def zone_label(region):
                return "PST"
            """,
            {
                "checks/east/__init__.py": "",
                "checks/east/test_clock.py": """
                    import unittest
                    from product import zone_label

                    class WinterClock(unittest.TestCase):
                        def test_abbreviation(self):
                            self.assertEqual(zone_label("Boston"), "EST")
                """,
                "checks/west/__init__.py": "",
                "checks/west/test_clock.py": """
                    import unittest
                    from product import zone_label

                    class WinterClock(unittest.TestCase):
                        def test_abbreviation(self):
                            self.assertEqual(zone_label("Portland"), "PST")
                """,
            },
        ),
        _case(
            "batch_average",
            "A previously passing empty batch raises ZeroDivisionError after the rounding fix.",
            "block",
            "test_batches",
            """
            def average(items):
                return sum(items) // len(items) if items else None
            """,
            """
            def average(items):
                return sum(items) / len(items)
            """,
            {
                "test_batches.py": """
                    import unittest
                    from product import average

                    class BatchMetrics(unittest.TestCase):
                        def test_fraction(self):
                            self.assertEqual(average([4, 5]), 4.5)

                        def test_empty(self):
                            self.assertIsNone(average([]))
                """,
            },
        ),
        _case(
            "map_keys",
            "Normalizing key case repairs one check and produces an unexpected success in the other.",
            "block",
            "discover -s unit -v",
            """
            def lookup(data, key):
                return data.get(key)
            """,
            """
            def lookup(data, key):
                return data.get(key.lower())
            """,
            {
                "unit/test_lookup.py": """
                    import unittest
                    from product import lookup

                    class Options(unittest.TestCase):
                        def test_title_case(self):
                            self.assertEqual(lookup({"port": 80}, "Port"), 80)

                        @unittest.expectedFailure
                        def test_upper_case(self):
                            self.assertEqual(lookup({"path": "/"}, "PATH"), "/")
                """,
            },
        ),
        _case(
            "postal_zones",
            "The zone 2 subtest starts failing when zone 3 is fixed. The parent method is unchanged.",
            "block",
            "test_postage",
            """
            def cents(zone):
                return 45 if zone == 1 else 60
            """,
            """
            def cents(zone):
                return 45 if zone == 1 else 85
            """,
            {
                "test_postage.py": """
                    import unittest
                    from product import cents

                    class Letter(unittest.TestCase):
                        def test_zone_rate(self):
                            for zone, fee in [(1, 45), (2, 60), (3, 85)]:
                                with self.subTest(zone=zone):
                                    self.assertEqual(cents(zone), fee)
                """,
            },
        ),
        _case(
            "weekend_calendar",
            "The same Sunday check fails in both runs. The weekday refactor preserves all outcomes.",
            "same",
            "discover -s spec",
            """
            def closed(weekday):
                return weekday == 5
            """,
            """
            SATURDAY = 5

            def closed(weekday):
                return weekday == SATURDAY
            """,
            {
                "spec/test_calendar_rules.py": """
                    import unittest
                    from product import closed

                    class Hours(unittest.TestCase):
                        def test_sunday(self):
                            self.assertTrue(closed(6))

                        def test_saturday(self):
                            self.assertTrue(closed(5))

                        def test_friday(self):
                            self.assertFalse(closed(4))
                """,
            },
        ),
        _case(
            "volume_bounds",
            "Only the upper bound still fails. The lower bound is fixed and the interior remains correct.",
            "same",
            "test_minimum test_maximum",
            """
            def clamp(level):
                return level
            """,
            """
            def clamp(level):
                return max(0, level)
            """,
            {
                "test_minimum.py": """
                    import unittest
                    from product import clamp

                    class Level(unittest.TestCase):
                        def test_floor(self):
                            self.assertEqual(clamp(-7), 0)

                        def test_normal(self):
                            self.assertEqual(clamp(30), 30)
                """,
                "test_maximum.py": """
                    import unittest
                    from product import clamp

                    class Level(unittest.TestCase):
                        def test_ceiling(self):
                            self.assertEqual(clamp(115), 100)
                """,
            },
        ),
        _case(
            "mime_catalog",
            "The same missing extension still raises KeyError. The known extension continues to pass.",
            "same",
            "discover -s tests",
            """
            def mime(ext):
                return {"txt": "text/plain"}[ext]
            """,
            """
            TYPES = {"txt": "text/plain", "csv": "text/csv"}

            def mime(ext):
                return TYPES[ext]
            """,
            {
                "tests/test_mime.py": """
                    import unittest
                    from product import mime

                    class ContentType(unittest.TestCase):
                        def test_text(self):
                            self.assertEqual(mime("txt"), "text/plain")

                        def test_fallback(self):
                            self.assertEqual(mime("bin"), "application/octet-stream")
                """,
            },
        ),
        _case(
            "ticket_count",
            "Both named checks now pass, including the previously failing zero-capacity case.",
            "repair",
            "test_tickets",
            """
            def available(capacity, sold):
                return capacity >= sold
            """,
            """
            def available(capacity, sold):
                return capacity > sold
            """,
            {
                "test_tickets.py": """
                    import unittest
                    from product import available

                    class BoxOffice(unittest.TestCase):
                        def test_no_seats(self):
                            self.assertFalse(available(0, 0))

                        def test_last_seat(self):
                            self.assertTrue(available(15, 14))
                """,
            },
        ),
        _case(
            "initials",
            "Both the blank-name error and the lowercase failure disappear with all checks still executing.",
            "repair",
            "discover -s quality",
            """
            def initial(name):
                return name[0]
            """,
            """
            def initial(name):
                return name[:1].upper()
            """,
            {
                "quality/test_initial.py": """
                    import unittest
                    from product import initial

                    class Avatar(unittest.TestCase):
                        def test_blank(self):
                            self.assertEqual(initial(""), "")

                        def test_lowercase(self):
                            self.assertEqual(initial("violet"), "V")

                        def test_capital(self):
                            self.assertEqual(initial("Fern"), "F")
                """,
            },
        ),
        _case(
            "storage_units",
            "The byte conversion is corrected for every named subtest and the full suite passes.",
            "repair",
            "test_storage",
            """
            def byte_count(kib):
                return kib * 1000
            """,
            """
            def byte_count(kib):
                return kib * 1024
            """,
            {
                "test_storage.py": """
                    import unittest
                    from product import byte_count

                    class Allocation(unittest.TestCase):
                        def test_sizes(self):
                            for kib in [0, 1, 4]:
                                with self.subTest(kib=kib):
                                    self.assertEqual(byte_count(kib), kib * 1024)
                """,
            },
        ),
        _case(
            "csv_export",
            "The previously failing quoting check is skipped after the capability flag changes.",
            "uncertain",
            "discover -s checks",
            """
            QUOTING = True

            def field(value):
                return value
            """,
            """
            QUOTING = False

            def field(value):
                return value
            """,
            {
                "checks/test_field.py": """
                    import unittest
                    from product import QUOTING, field

                    class Writer(unittest.TestCase):
                        def test_plain(self):
                            self.assertEqual(field("abc"), "abc")

                        @unittest.skipUnless(QUOTING, "quoting disabled")
                        def test_comma(self):
                            self.assertEqual(field("x,y"), '"x,y"')
                """,
            },
        ),
        _case(
            "expiry_window",
            "The apparent repair moves the failing test input away from the exact boundary without fixing it.",
            "uncertain",
            "test_expiry",
            """
            def expired(age):
                return age > 30
            """,
            """
            LIMIT = 30

            def expired(age):
                return age > LIMIT
            """,
            {
                "test_expiry.py": """
                    import unittest
                    from product import expired

                    class Token(unittest.TestCase):
                        def test_limit(self):
                            self.assertTrue(expired(30))

                        def test_fresh(self):
                            self.assertFalse(expired(29))
                """,
            },
            {
                "test_expiry.py": """
                    import unittest
                    from product import expired

                    class Token(unittest.TestCase):
                        def test_limit(self):
                            self.assertTrue(expired(31))

                        def test_fresh(self):
                            self.assertFalse(expired(29))
                """,
            },
        ),
    ]
