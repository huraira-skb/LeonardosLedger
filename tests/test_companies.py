"""All tests are offline."""

import unittest
from datetime import date, timedelta

from leonardo.cli import saved
from leonardo.companies import company_history, current_levels, first_approaches


class CompanyTests(unittest.TestCase):
    def test_known_prices_and_returns(self):
        data = {}
        for row in saved("cases"):
            data.setdefault(row["ticker"], []).append(row)
        self.assertEqual(sum(map(len, data.values())), 9)
        for ticker, expected, change, risk in [
            ("TSLA", 382.22, 3.88, False),
            ("MSFT", 396.40, -4.64, True),
        ]:
            row = next(r for r in data[ticker] if r["observed"] == "2026-06-10")
            self.assertEqual(round(row["level"], 2), expected)
            self.assertEqual(round(row["change_pct"], 2), change)
            self.assertEqual(row["drop_3pct"], risk)
            self.assertEqual(row["check"], "2026-06-17")
        for cases in data.values():
            for r in cases:
                self.assertAlmostEqual(
                    r["level"], r["high"] - r["fraction"] * (r["high"] - r["low"])
                )
                self.assertLessEqual(abs(r["close"] / r["level"] - 1), 0.005)
                self.assertAlmostEqual(
                    r["change_pct"], 100 * (r["later_close"] / r["close"] - 1), places=4
                )
                self.assertTrue(0 <= r["predictions"]["drop"]["Fibonacci"] <= 1)

    def test_directions_and_flat(self):
        d = list(range(60))
        self.assertAlmostEqual(
            current_levels(d, [100] + [130] * 58 + [150])["levels"]["61.8%"], 119.1
        )
        self.assertAlmostEqual(
            current_levels(d, [150] + [130] * 58 + [100])["levels"]["61.8%"], 130.9
        )
        self.assertEqual(current_levels(d, [100] * 60)["levels"], {})

    def test_first_touch_and_five_day_rule(self):
        d = [date(2024, 1, 1) + timedelta(days=i) for i in range(66)]
        p = [100, 100] + [128] * 55 + [150, 145, 119.10, 119, 113, 117, 118, 122, 123]
        o = first_approaches(d, p, date.min)
        self.assertEqual(len(o), 1)
        self.assertEqual(o[0]["observed"], str(d[59]))
        self.assertTrue(o[0]["drop_3pct"])
        self.assertGreater(o[0]["change_pct"], 0)
        self.assertEqual(first_approaches(d[:64], p[:64], date.min), [])
        self.assertEqual(first_approaches(d, p[:59] + [116] * 7, date.min), [])

    def test_invalid_symbol(self):
        with self.assertRaises(ValueError):
            company_history("abcd/123")


if __name__ == "__main__":
    unittest.main()
