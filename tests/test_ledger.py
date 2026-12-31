"""Run offline tests with python -m unittest. Set LEDGER_NATIVE=1 to test C too."""

import itertools
import os
import random
import unittest
from datetime import date, timedelta

from leonardo.cli import saved, score_entry
from leonardo.diagnostics import grid_summary, paired_month_check
from leonardo.experiment import MODELS, TARGETS, UNIVERSE, summarize, windows
from leonardo.features import features, load_native
from leonardo.model import drop_label, forecasts
from leonardo.prices import read_prices


def history():
    rng = random.Random(7)
    days = [date(2020, 1, 1) + timedelta(days=i) for i in range(1100)]
    return days, [100 + rng.uniform(-4, 4) for _ in days]


class LedgerTests(unittest.TestCase):
    def test_two_outcomes_can_coexist(self):
        self.assertEqual(drop_label([100, 97, 101, 99, 98, 105], 0), 1)
        self.assertEqual(drop_label([100, 99, 98, 99, 98, 97], 0), 1)
        self.assertEqual(drop_label([100, 101, 100, 99, 98, 97.01, 90], 0), 0)
        self.assertIsNone(drop_label([100, 90, 87, 90, 96], 0))
        d, _ = history()
        p = [100] * 60 + [97, 98, 99, 101, 103]
        for target in TARGETS:
            rows = windows(d[:65], p, target)
            self.assertEqual(rows[0][3], 1)
            self.assertTrue(all(r[3] is None for r in rows[1:]))

    def test_unseen_future_does_not_change_forecast(self):
        d, p = history()
        for target in TARGETS:
            orig = windows(d, p, target)
            new = windows(d, p[:801] + [200] * (len(p) - 801), target)
            k = 800 - 59
            self.assertEqual(orig[k][1], new[k][1])
            self.assertEqual(forecasts(orig, [orig[k]]), forecasts(new, [new[k]]))
            # Labels completed on the forecast date itself are also withheld.
            changed = [(t, x, end, 1 - y if end == d[800] else y) for t, x, end, y in orig]
            self.assertEqual(forecasts(orig, [orig[k]]), forecasts(changed, [changed[k]]))

    def test_scores_and_dates(self):
        data = saved("events")
        predictions = saved("forecasts")
        summary = saved("summary")
        rebuilt = summarize(data, predictions)
        for key in ("events", "scores"):
            self.assertEqual(rebuilt[key], summary[key])
        for t in TARGETS:
            self.assertEqual(paired_month_check(predictions, t), summary["checks"][t])
            self.assertEqual(summary["scores"][t]["n"], 1184)
            for s in UNIVERSE:
                rows = [r for r in predictions if r["target"] == t and r["ticker"] == s]
                self.assertEqual(len(rows), 148)
                self.assertTrue(all(a["check"] <= b["day"] for a, b in itertools.pairwise(rows)))
                self.assertTrue(all(0 <= r[m] <= 1 for r in rows for m in MODELS))
        for band in data.values():
            for events in band.values():
                for s in UNIVERSE:
                    rows = [r for r in events if r["ticker"] == s]
                    self.assertTrue(
                        all(a["check"] <= b["day"] for a, b in itertools.pairwise(rows))
                    )

    def test_comparisons(self):
        grid = saved("grid")
        self.assertEqual(grid_summary(grid), saved("summary")["grid"])
        self.assertEqual(sum(g["higher"] * 93 >= g["n"] * 45 for g in grid), 28)
        b = saved("summary")["events"]["0.005"]
        self.assertEqual(b["same_dates"], 56)
        self.assertEqual(b["Fibonacci"]["two_higher"], 30)
        self.assertEqual(b["Round"]["two_higher"], 27)
        self.assertEqual((b["Fibonacci"]["higher"], b["Fibonacci"]["n"]), (45, 93))

    def test_paper_forecast(self):
        d, _ = history()
        p = [100, 97, 97, 99, 98, 101, 85]
        entry = {
            "snapshot": {"as_of": str(d[0]), "close": 100},
            "horizon": 5,
            "probabilities": {t: {m: 0.75 for m in MODELS} for t in TARGETS},
        }
        score = score_entry(entry, d[:7], p)
        self.assertEqual(score["y"], {"higher": 1, "drop": 1})
        self.assertEqual(score["errors"]["higher"]["Trend"], 0.0625)
        self.assertEqual(score["check"], str(d[5]))
        with self.assertRaises(ValueError):
            score_entry(entry, d[:5], p[:5])
        with self.assertRaises(ValueError):
            score_entry(entry, d[:7], [110] + p[1:])

    def test_invalid_prices(self):
        for s in [
            "Date,Close\n2024-01-04,0",
            "Date,Close\n2024-01-04,NaN",
            "Date,Close\n2024-01-04,1\n2024-01-04,2",
        ]:
            with self.assertRaises(ValueError):
                read_prices(s, date.min, date.max)

    @unittest.skipUnless(os.getenv("LEDGER_NATIVE") == "1", "Optional C module")
    def test_native(self):
        native = load_native()
        _, prices = history()
        for i in range(60, len(prices), 5):
            w = prices[i - 60 : i]
            for a, b in zip(features(w), native(w)):
                self.assertAlmostEqual(a, b, places=12)
        self.assertEqual(native([100] * 60), features([100] * 60))


if __name__ == "__main__":
    unittest.main()
