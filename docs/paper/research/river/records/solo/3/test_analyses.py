import unittest
from itertools import combinations, product

import north
import south


class Analyses(unittest.TestCase):
    def test_bursts(self):
        readings = [1, 3, 2, 3, 0, -1, 4, 4, 1]
        self.assertEqual(north.bursts(readings, 3, 1), [(1, 3), (6, 7)])
        self.assertEqual(north.bursts(readings, 3, 0), [(1, 1), (3, 3), (6, 7)])
        self.assertEqual(north.bursts(readings, 3, 2), [(1, 7)])
        self.assertEqual(north.bursts(readings, 5, 100), [])

    def test_dips(self):
        readings = [0, -1, 2, 1, 3, -1, 0, 1]
        self.assertEqual(south.dips(readings, 2, 2), [(0, 1, 5), (5, 7, 6)])

    def test_extrema(self):
        readings = [0, 0, 2, 2, 1, 1, 0, 0, 2, -1, -1]
        self.assertEqual(north.crests(readings), [2, 8])
        self.assertEqual(south.turns(readings), [3, 7, 8])
        self.assertEqual(north.crests([4, 4]), [])
        self.assertEqual(south.turns([]), [])

    def test_crossings(self):
        self.assertEqual(south.crossings([0, 1, 0, 1, 0, -1, 0, 0, 1, -1], 0),
                         [5, 8, 9])
        self.assertEqual(south.crossings([2, 2, 2], 2), [])

    def test_pivots(self):
        self.assertEqual(north.pivots([1, -1, 0, 0, 5, -5]), [2, 3])
        self.assertEqual(north.pivots([9]), [0])
        self.assertEqual(north.pivots([]), [])

    def test_windows(self):
        readings = [1, 4, 6, -1, -1]
        self.assertEqual(north.smooth(readings, 2), [1, 4, -1, -1])
        self.assertEqual(south.drain(readings, 3), [5, 7, 7])
        self.assertEqual(south.drain(readings, 4), [10, 12])
        self.assertEqual(north.smooth(readings, 1), readings)
        self.assertEqual(south.drain(readings, 1), [0] * 5)
        self.assertEqual(south.drain(readings, 6), [])
        self.assertEqual(north.smooth(readings, 6), [])
        self.assertEqual(readings, [1, 4, 6, -1, -1])

    def test_best_intervals_against_enumeration(self):
        for size in range(6):
            for values in product((-2, 0, 3), repeat=size):
                xs = list(values)
                intervals = [(i, j) for i in range(size) for j in range(i, size)]

                def choose(condition, prefer):
                    options = [(i, j) for i, j in intervals if condition(xs[i:j+1])]
                    return prefer(options, key=lambda pair: pair[1] - pair[0], default=None)

                self.assertEqual(north.calm(xs, 2),
                                 choose(lambda w: max(w) - min(w) <= 2, max))
                self.assertEqual(south.survey(xs, 2),
                                 choose(lambda w: len(set(w)) <= 2, max))
                self.assertIsNone(south.survey(xs, 0))
                self.assertEqual(north.rise(xs, 4), choose(lambda w: sum(w) >= 4, min))
                self.assertEqual(south.match(xs, 0), choose(lambda w: sum(w) == 0, min))
                self.assertEqual(south.match(xs, -2), choose(lambda w: sum(w) == -2, min))
                self.assertEqual(tuple(xs), values)

    def test_exact_counts_against_combinations(self):
        for size in range(7):
            for values in product((-3, 2), repeat=size):
                xs = list(values)
                for count in range(5):
                    for width, select in [(1, north.beacons), (2, south.gates)]:
                        starts = range(size - width + 1)
                        scores = [
                            sum(sum(xs[i:i + width]) for i in chosen)
                            for chosen in combinations(starts, count)
                            if all(b - a >= 2 for a, b in zip(chosen, chosen[1:]))
                        ]
                        self.assertEqual(select(xs, count), max(scores, default=None))
                self.assertEqual(tuple(xs), values)

    def test_maximum_length(self):
        readings = [-1] * 200
        self.assertEqual(north.beacons(readings, 100), -100)
        self.assertEqual(south.gates(readings, 100), -200)
        self.assertEqual(south.match(readings, -200), (0, 199))
        self.assertIsNone(north.rise(readings, 1))
        self.assertEqual(north.calm(readings, 0), (0, 199))
        self.assertEqual(south.survey(readings, 1), (0, 199))
