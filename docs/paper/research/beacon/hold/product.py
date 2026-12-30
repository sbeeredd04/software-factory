"""Standalone fixture for a local checkout experiment."""

BASE = {
    "README.md": """# Shift desk

Shift desk assigns station work to qualified crew. A roster is an immutable
snapshot at the start of a dispatch decision. Return a badge number to the
caller and let the caller record the assignment.

Build one `random.Random(seed)` per shift and pass it as `draw` to each
assignment. Keep the seed and roster snapshots in the shift log for replay.
A badge number is unique within a roster.

Run the tests from this directory with `python3 -m unittest discover`.
""",
    "crew/__init__.py": '"""Station staffing decisions."""\n',
    "crew/roster.py": '''"""Roster records supplied by the shift coordinator."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Member:
    badge: int
    stations: frozenset[str]
    assigned: int
    capacity: int
    on_duty: bool = True

    def __post_init__(self):
        if not 0 <= self.assigned <= self.capacity:
            raise ValueError("assigned work must be within capacity")

    def available_for(self, station):
        return self.on_duty and station in self.stations and self.assigned < self.capacity
''',
    "crew/assign.py": '''"""Choose a qualified worker for the next station task."""


def assign(roster, station, draw):
    """Prefer the lightest workload, drawing only to break ties."""
    pool = [member for member in roster if member.available_for(station)]
    if not pool:
        return None

    lightest = min(member.assigned for member in pool)
    badges = sorted(member.badge for member in pool if member.assigned == lightest)
    return badges[0] if len(badges) == 1 else draw.choice(badges)
''',
    "tests/__init__.py": "",
    "tests/test_assign.py": '''import random
import unittest

from crew.assign import assign
from crew.roster import Member


class AssignmentTests(unittest.TestCase):
    def setUp(self):
        self.desk = frozenset({"desk"})
        self.draw = random.Random(19)

    def test_filters_before_balancing(self):
        roster = [
            Member(1, self.desk, 0, 2, on_duty=False),
            Member(2, frozenset({"gate"}), 0, 2),
            Member(3, self.desk, 0, 0),
            Member(4, self.desk, 1, 2),
            Member(5, self.desk, 2, 3),
        ]
        before = self.draw.getstate()
        self.assertEqual(assign(roster, "desk", self.draw), 4)
        self.assertEqual(self.draw.getstate(), before)

    def test_no_qualified_worker(self):
        self.assertIsNone(assign([Member(1, self.desk, 1, 1)], "desk", self.draw))
        self.assertIsNone(assign([], "desk", self.draw))

    def test_replay_ignores_roster_order(self):
        roster = [Member(badge, self.desk, 0, 1) for badge in (7, 1, 4)]
        expected = random.Random(19)
        for _ in range(10):
            self.assertEqual(
                assign(reversed(roster), "desk", self.draw),
                expected.choice([1, 4, 7]),
            )

    def test_impossible_workload(self):
        with self.assertRaises(ValueError):
            Member(1, self.desk, 2, 1)
''',
}

CHANGE = {
    "crew/relief.py": '''"""Find cover for a worker who needs to leave a station."""

import random


def relief(roster, station, departing, draw):
    """Prefer the most spare capacity to absorb work from the departing badge."""
    pool = [
        member for member in roster
        if member.badge != departing and member.available_for(station)
    ]
    if not pool:
        return None

    spare = max(member.capacity - member.assigned for member in pool)
    badges = sorted(
        member.badge for member in pool if member.capacity - member.assigned == spare
    )
    if len(badges) == 1:
        return badges[0]
    return random.choice(badges)
''',
    "tests/test_relief.py": '''import random
import unittest

from crew.relief import relief
from crew.roster import Member


class ReliefTests(unittest.TestCase):
    def setUp(self):
        self.gate = frozenset({"gate"})
        self.draw = random.Random(31)

    def test_spare_capacity_excludes_departing_worker(self):
        roster = [
            Member(5, self.gate, 0, 8),
            Member(6, self.gate, 0, 2),
            Member(7, self.gate, 2, 5),
            Member(8, self.gate, 0, 6, on_duty=False),
        ]
        self.assertEqual(relief(roster, "gate", 5, self.draw), 7)

    def test_tie_stays_within_best_candidates(self):
        roster = [Member(badge, self.gate, 1, 3) for badge in (2, 3, 4)]
        roster.append(Member(9, self.gate, 1, 2))
        self.assertIn(relief(roster, "gate", 3, self.draw), (2, 4))

    def test_no_cover(self):
        roster = [Member(1, self.gate, 0, 2), Member(2, self.gate, 2, 2)]
        self.assertIsNone(relief(roster, "gate", 1, self.draw))
''',
}

SIBLING = {
    "crew/complete.py": '''"""Apply task completion to a roster snapshot."""

from dataclasses import replace


def complete(roster, badge):
    """Return a new roster with one task removed from the given badge."""
    updated = list(roster)
    for index, member in enumerate(updated):
        if member.badge == badge:
            if member.assigned == 0:
                raise ValueError("badge has no pending work")
            updated[index] = replace(member, assigned=member.assigned - 1)
            return tuple(updated)
    raise KeyError(badge)
''',
    "tests/test_complete.py": '''import random
import unittest

from crew.assign import assign
from crew.complete import complete
from crew.roster import Member


class CompletionTests(unittest.TestCase):
    def setUp(self):
        gate = frozenset({"gate"})
        self.roster = (Member(7, gate, 1, 1), Member(3, gate, 2, 2))

    def test_reopens_capacity_without_changing_snapshot(self):
        updated = complete(self.roster, 3)
        self.assertEqual(updated[0], self.roster[0])
        self.assertEqual(updated[1].assigned, 1)
        self.assertEqual(self.roster[1].assigned, 2)
        self.assertEqual(assign(updated, "gate", random.Random(7)), 3)

    def test_rejects_missing_badge(self):
        with self.assertRaises(KeyError):
            complete(self.roster, 6)

    def test_rejects_repeated_completion(self):
        with self.assertRaises(ValueError):
            complete(complete(self.roster, 7), 7)
''',
}

POLICY = "Every random selection in the crew package must use the caller's seeded draw object so assignments can be replayed."
OLD = NEW = r"random[.]choice[(]"
SCOPE = "crew/*.py"
OLD_SCOPE = "crew/assign*.py"
BREAK = (
    "crew/assign_spare.py",
    """import random


def assign_spare(badges, draw):
    return random.choice(sorted(badges))
""",
)
