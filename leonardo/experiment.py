"""Reproduce the eight-stock historical tests in Leonardo's Ledger."""

import json
from datetime import date
from pathlib import Path
from statistics import mean, median

from leonardo.companies import company_history, first_approaches
from leonardo.diagnostics import grid_summary, paired_month_check
from leonardo.features import FIB, ROUND, features
from leonardo.model import MODELS, drop_label, forecasts
from leonardo.prices import HORIZON, LOOKBACK, read_prices

UNIVERSE = {
    "AAPL": "Apple",
    "MSFT": "Microsoft",
    "NVDA": "NVIDIA",
    "TSLA": "Tesla",
    "JPM": "JPMorgan Chase",
    "XOM": "ExxonMobil",
    "TM": "Toyota",
    "TSM": "TSMC",
}
START, END = date(2022, 1, 1), date(2026, 12, 29)
TEST_FROM = 2024
BANDS = (0.0025, 0.005, 0.010)
LEVELS = {"Fibonacci": FIB, "Round": ROUND}
TARGETS = ("higher", "drop")


def nonoverlapping(candidates):
    """A second outcome window may start at the previous window's last close."""
    kept = []
    for x in candidates:
        if not kept or x["observed"] >= kept[-1]["check"]:
            kept.append(x)
    return kept


def events(ticker, days, prices, levels, tolerance):
    raw = first_approaches(days, prices, START, levels, tolerance)
    out = []
    for e in nonoverlapping(raw):
        out.append(
            {
                "ticker": ticker,
                "day": e["observed"],
                "check": e["check"],
                "level": e["fraction"],
                "change": e["change_pct"],
                "drop": int(e["drop_3pct"]),
                "two_higher": int(e["two_higher"]),
                "higher": int(e["later_close"] > e["close"]),
            }
        )
    return out


def windows(days, prices, target, engine=features):
    """Use [t-59,t] for predictors, [t+1,t+5] for labels only."""
    if target not in TARGETS:
        raise ValueError("Unknown target")
    rows = []
    for t in range(LOOKBACK - 1, len(days)):
        x = engine(prices[t - LOOKBACK + 1 : t + 1])
        j = t + HORIZON
        settled = days[j] if j < len(days) else None
        y = None
        if settled:
            y = int(prices[j] > prices[t]) if target == "higher" else drop_label(prices, t)
        rows.append((days[t], x, settled, y))
    return rows


def make_prediction(days, prices, engine=features):
    """A one-date replay refits only on labels completed before the selected session."""
    ans = {}
    for target in TARGETS:
        rows = windows(days, prices, target, engine)
        ans[target] = forecasts(rows, [rows[-1]])[0]
    return ans


def walk_forward(ticker, days, prices, engine=features):
    """Once per year, train and score the models on precisely the same dates."""
    records = []
    for target in TARGETS:
        rows = windows(days, prices, target, engine)
        for year in range(TEST_FROM, END.year + 1):
            test = [r for r in rows if r[0].year == year and r[2] and r[2].year == year][::HORIZON]
            if not test:
                continue
            for (day, _, end, y), probs in zip(test, forecasts(rows, test)):
                records.append(
                    dict(
                        ticker=ticker,
                        day=str(day),
                        check=str(end),
                        target=target,
                        y=y,
                        **{k: round(v, 9) for k, v in probs.items()},
                    )
                )
    return records


def summarize_events(xs):
    if not xs:
        return {"n": 0}
    return {
        "n": len(xs),
        "higher": sum(x["higher"] for x in xs),
        "drops": sum(x["drop"] for x in xs),
        "two_higher": sum(x["two_higher"] for x in xs),
        "mean_change": mean(x["change"] for x in xs),
        "median_change": median(x["change"] for x in xs),
    }


def scores(rows):
    if not rows:
        return {"n": 0}
    out = {"n": len(rows), "positive": sum(r["y"] for r in rows)}
    for model in MODELS:
        cutoff = 0.50 if rows[0]["target"] == "higher" else 0.20
        pos = [r for r in rows if r[model] >= cutoff]
        out[model] = {
            "brier": mean((r[model] - r["y"]) ** 2 for r in rows),
            "correct": sum((r[model] >= cutoff) == r["y"] for r in rows),
            "alerts": len(pos),
            "hits": sum(r["y"] for r in pos),
        }
    return out


def summarize(raw, predictions):
    event_scores = {}
    for band in BANDS:
        tab = raw[str(band)]
        pairs = {k: {(e["ticker"], e["day"]) for e in tab[k]} for k in LEVELS}
        event_scores[str(band)] = {
            "same_dates": len(pairs["Round"] & pairs["Fibonacci"]),
            **{k: summarize_events(tab[k]) for k in LEVELS},
        }
    return {
        "events": event_scores,
        "scores": {t: scores([r for r in predictions if r["target"] == t]) for t in TARGETS},
    }


def load_stock(symbol, directory=None):
    if directory is not None:
        p = Path(directory) / (symbol + ".csv")
        days, prices = read_prices(p.read_text(encoding="utf-8-sig"), START, END)
    else:
        d, p = company_history(symbol, END)
        pairs = [(dt, v) for dt, v in zip(d, p) if START <= dt <= END]
        if not pairs:
            raise ValueError(f"No data available for {symbol} in the fixed study period.")
        days, prices = map(list, zip(*pairs))
    if len(days) != 1252 or days[0] != date(2022, 1, 3) or days[-1] != END:
        raise ValueError(
            f"{symbol} is missing some of the original 1,252 closes. Use a local daily CSV archive to replicate this fixed study."
        )
    return days, prices


def run(directory=None, engine=features):
    """Save derived observations only. Individual daily price histories stay local."""
    raw = {str(b): {k: [] for k in LEVELS} for b in BANDS}
    predictions, demos = [], []
    # 41 pairs: 25/75, 25.5/74.5, ..., 45/55. Overlap is expected.
    grid_raw = {k / 200: [] for k in range(50, 91)}
    common = None
    for position, symbol in enumerate(UNIVERSE):
        print(f"Reading {symbol}", flush=True)
        dates, p = load_stock(symbol, directory)
        if common is not None and dates != common:
            raise ValueError("Mismatched calendars")
        common = dates
        for b in BANDS:
            for name, levels in LEVELS.items():
                raw[str(b)][name].extend(events(symbol, dates, p, levels, b))
        for q, store in grid_raw.items():
            store.extend(events(symbol, dates, p, (q, 1 - q), 0.005))
        predictions.extend(walk_forward(symbol, dates, p, engine))
        if position < 4:
            # Retain the four featured companies' cases, even when a second signal
            # is observed within five sessions of another. Mark the distinction in docs.
            for e in first_approaches(dates, p, date(2026, 1, 1)):
                i = dates.index(date.fromisoformat(e["observed"]))
                e["ticker"] = symbol
                e["predictions"] = make_prediction(dates[: i + 1], p[: i + 1], engine)
                e["path_pct"] = [round(100 * (x / p[i] - 1), 5) for x in p[i : i + HORIZON + 1]]
                demos.append(e)
    grid = [dict(low=q, high=round(1 - q, 4), **summarize_events(g)) for q, g in grid_raw.items()]
    summary = summarize(raw, predictions)
    summary["checks"] = {t: paired_month_check(predictions, t) for t in TARGETS}
    summary["grid"] = grid_summary(grid)
    return {
        "summary": summary,
        "cases": demos,
        "events": raw,
        "forecasts": predictions,
        "grid": grid,
    }


def export(result, folder):
    dest = Path(folder)
    dest.mkdir(exist_ok=False, parents=True)
    for key, data in result.items():
        (dest / (key + ".json")).write_text(
            json.dumps(data, allow_nan=False, indent=2 if key in {"cases", "summary"} else None)
            + "\n",
            encoding="utf8",
        )
