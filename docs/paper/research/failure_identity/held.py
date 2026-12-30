"""Independent paired unittest histories. The base trees all have a known failure."""
from textwrap import dedent


def cases():
    results = []
    run = "python3 -B -m unittest test_product"
    discover = "python3 -B -m unittest discover -s . -p test_product.py"

    def add(key, before, after, tests, expected, reason, *, edited=None, command=run):
        def tree(product, suite):
            return {"product.py": product, "test_product.py": dedent(suite).lstrip()}

        results.append(dict(id=key, files=tree(before, tests),
                            change=tree(after, edited or tests), command=command,
                            expected=expected, reason=reason))

    # Each folded sheet supplies four page faces.
    def sheets(expr):
        return f"def sheets(pages):\n    return {expr}\n"

    bindery = """
        import unittest
        import product

        class Bindery(unittest.TestCase):
            def test_insert(self):
                self.assertEqual(product.sheets(1), 1)

            def test_leaf(self):
                self.assertEqual(product.sheets(2), 1)

            def test_sheet(self):
                self.assertEqual(product.sheets(4), 1)
    """
    old = sheets("(pages + 2) // 4")
    fixed = sheets("(pages + 3) // 4")
    add("short_run", old, sheets("(pages + 1) // 4"), bindery, "block",
        "The two-page leaf now fails alongside the known single-page failure.")
    add("fold_boundary", old, sheets("pages // 4 + 1"), bindery, "block",
        "The insert is fixed but four pages now consume two sheets.", command=discover)
    add("partial_repair", sheets("(pages + 1) // 4"), old, bindery, "same",
        "The leaf is repaired. Only the original insert failure remains.")
    add("equivalent_formula", old, sheets("divmod(pages + 2, 4)[0]"), bindery, "same",
        "The same insert assertion fails with identical values.", command=discover)
    add("round_up", old, fixed, bindery, "repair",
        "All three sizes now use one folded sheet.")
    add("repurposed_method", old, sheets("min(1, (pages + 3) // 4)"), bindery,
        "uncertain", "The same method now checks five pages instead of one. "
        "The original check disappeared, so its failure cannot be carried forward.",
        edited=bindery.replace("sheets(1), 1", "sheets(5), 2"))
    add("selection_loss", old, sheets("pages // 4"), bindery, "uncertain",
        "The renamed two-page test falls outside the name filter and would fail.",
        edited=bindery.replace("test_leaf", "test_pair"),
        command="python3 -B -m unittest -k test_i -k test_l -k test_s test_product")
    add("early_stop", old, sheets("pages // 4"), bindery, "uncertain",
        "Failfast stops at the insert in each run. It never checks the changed leaf.",
        command="python3 -B -m unittest -f test_product")

    # Compass points at the centers of eight 45-degree sectors.
    def rose(north="N", east="E", wrap=False):
        return (f"POINTS = ({north!r}, 'NE', {east!r}, 'SE', 'S', 'SW', 'W', 'NW')\n"
                f"WRAP = {wrap!r}\n\n"
                "def point(degrees):\n"
                "    if not WRAP and degrees < 0:\n"
                "        raise ValueError(degrees)\n"
                "    return POINTS[(degrees % 360) // 45]\n")

    bearings = """
        import unittest
        import product

        class Bearings(unittest.TestCase):
            def test_cardinals(self):
                for angle, label in [(0, 'N'), (90, 'E'), (180, 'S'), (270, 'W')]:
                    with self.subTest(angle=angle, point=label):
                        self.assertEqual(product.point(angle), label)
    """
    north = rose(north="NW")
    east = rose(east="NE")
    add("rotated_mark", north, east, bearings, "block",
        "The same method fails once in each run. East replaces north as the bad subtest.")
    add("two_marks", north, rose("NW", "NE"), bearings, "block",
        "The east subtest now fails as well as north.", command=discover)
    add("missing_mark", north, rose().replace(
        "return POINTS[", "return POINTS[:1]["), bearings, "block",
        "North is repaired but east, south and west now raise IndexError.")
    scalars = """
        import unittest
        import product

        class Bearings(unittest.TestCase):
            def test_north(self):
                self.assertEqual(product.point(0), 'N')

            def test_east(self):
                self.assertEqual(product.point(90), 'E')
    """
    add("receiver_fault", north, rose().replace("POINTS[", "POINTS[:1]["), scalars,
        "block", "A new east error replaces the known north assertion failure.")
    add("negative_policy", north, rose("NW", wrap=True), scalars + """
            @unittest.expectedFailure
            def test_counterclockwise(self):
                self.assertEqual(product.point(-90), 'W')
    """, "block", "The expected negative-angle failure becomes an unexpected success "
        "while north still fails.")
    add("policy_removed", north, north + "\nFULL_CIRCLE = True\n", scalars.replace(
        "def test_east", "@unittest.expectedFailure\n            def test_east").replace(
        "point(90)", "point(-270)"), "block",
        "Removing the expected-failure marker exposes a new east error.",
        edited=scalars.replace("point(90)", "point(-270)"))
    add("mode_disabled", rose("NW", wrap=True), north, scalars + """
            @unittest.skipUnless(product.WRAP, 'no wraparound')
            def test_counterclockwise(self):
                self.assertEqual(product.point(-90), 'W')
    """, "uncertain", "The passing counterclockwise check becomes a skip. "
        "The reported run count and north failure stay the same.")
    return results
