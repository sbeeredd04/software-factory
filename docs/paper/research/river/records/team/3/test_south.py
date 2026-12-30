import unittest

import south


class DownstreamTests(unittest.TestCase):
    def test_dips_boundaries_and_equality(self):
        self.assertEqual(south.dips([1, -1, 2, 1, 4, 0, 0], 2, 2),
                         [(0, 1, 4), (5, 6, 4)])
        self.assertEqual(south.dips([], 0, 1), [])

    def test_turns_last_of_plateau(self):
        self.assertEqual(south.turns([1, 1, 2, 3, 3, -1, -1, 0, -1]), [4, 6, 7])
        self.assertEqual(south.turns([2, 2, 2]), [])

    def test_survey_earliest_and_zero(self):
        self.assertEqual(south.survey([1, 1, 2, 2, 3, 3], 2), (0, 3))
        self.assertIsNone(south.survey([1], 0))
        self.assertIsNone(south.survey([], 2))

    def test_match_zero_negative_and_ties(self):
        self.assertEqual(south.match([2, -2, 0, 0], 0), (2, 2))
        self.assertEqual(south.match([-3, 1, 1, -3], -2), (0, 1))
        self.assertIsNone(south.match([1, 2], 0))
        self.assertIsNone(south.match([], 0))

    def test_crossings_ignore_equal_samples(self):
        self.assertEqual(south.crossings([1, 2, 1, 1, 0, 1, 0, 3], 1), [4, 7])
        self.assertEqual(south.crossings([1, 1], 1), [])

    def test_gates_exact_pairs(self):
        self.assertEqual(south.gates([-3, -4, -1, -2], 2), -10)
        self.assertEqual(south.gates([5, 6, 7, -30, 2, 3], 2), 18)
        self.assertEqual(south.gates([], 0), 0)
        self.assertIsNone(south.gates([2, 3, 4], 2))

    def test_drain_full_windows_only(self):
        xs = [1, 6, 4, -2]
        self.assertEqual(south.drain(xs, 3), [5, 8])
        self.assertEqual(south.drain(xs, 2), [5, 2, 6])
        self.assertEqual(south.drain(xs, 5), [])
        self.assertEqual(xs, [1, 6, 4, -2])
