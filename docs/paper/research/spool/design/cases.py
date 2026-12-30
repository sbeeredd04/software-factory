"""Two independent requests for a mailroom sorting application."""

BEFORE = "Route parcels weighing at least 500 grams to the large tray."
AFTER = "Route parcels weighing at least 750 grams to the large tray."


def primary(revised=False):
    requirement = AFTER if revised else BEFORE
    return f"---\ntitle: Parcel tray cutoff\nstatus: open\n---\n\n{requirement}\n"


def unrelated():
    return (
        "---\ntitle: Group envelopes by destination\nstatus: open\n---\n\n"
        "Sort envelopes by ascending destination code. Keep arrival order within "
        "each destination. Leave the input list unchanged.\n"
    )


INITIAL = {
    "mailroom.py": '''def tray(grams):
    return "large" if grams >= 1000 else "small"


def sort_envelopes(envelopes):
    return sorted(envelopes)
'''
}

DELIVERY = {
    "mailroom.py": INITIAL["mailroom.py"].replace(
        "sorted(envelopes)", "sorted(envelopes, key=lambda envelope: envelope[0])"
    ),
    "test_mailroom.py": '''import unittest

from mailroom import sort_envelopes


class EnvelopeTests(unittest.TestCase):
    def test_destinations_follow_code_order_and_ties_keep_arrival_order(self):
        arrivals = [("B", 9), ("A", 4), ("B", 3), ("A", 1)]
        original = arrivals.copy()
        self.assertEqual(sort_envelopes(arrivals), [("A", 4), ("A", 1), ("B", 9), ("B", 3)])
        self.assertEqual(arrivals, original)

    def test_empty_batch(self):
        self.assertEqual(sort_envelopes([]), [])
'''
}
