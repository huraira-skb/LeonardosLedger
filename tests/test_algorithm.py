"""Check the conversion from Fibonacci numbers to stock chart levels."""

import unittest

from leonardo.cli import saved
from leonardo.fibonacci import pullback_level, ratios, sequence


class AlgorithmTests(unittest.TestCase):
    def test_sequence(self):
        self.assertEqual(sequence(1), (1,))
        self.assertEqual(sequence(), (1, 1, 2, 3, 5, 8, 13, 21, 34, 55, 89))
        self.assertEqual(ratios(), (0.382, 0.618))
        with self.assertRaises(ValueError):
            sequence(0)

    def test_replays(self):
        for case in saved("cases"):
            price = pullback_level(case["low"], case["high"], case["fraction"])
            self.assertAlmostEqual(price, case["level"], places=7)
            self.assertLessEqual(abs(case["close"] / price - 1), 0.005)
            self.assertAlmostEqual(case["path_pct"][-1], case["change_pct"], places=4)
            self.assertEqual(min(case["path_pct"][1:]) <= -3, case["drop_3pct"])

    def test_bad_input(self):
        for args in [
            (100, 90, 0.382),
            (100, 100, 0.618),
            (100, 150, 38.2),
            (100, float("inf"), 0.618),
        ]:
            with self.assertRaises(ValueError):
                pullback_level(*args)
