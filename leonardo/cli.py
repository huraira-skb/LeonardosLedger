"""Leonardo's Ledger | A five-session research journal for market pullbacks."""

import argparse
import json
from datetime import date
from pathlib import Path

from leonardo.companies import company_history, current_levels, show_snapshot
from leonardo.experiment import (
    LEVELS,
    MODELS,
    START,
    TARGETS,
    UNIVERSE,
    export,
    make_prediction,
    run,
    summarize_events,
)
from leonardo.features import features, load_native
from leonardo.fibonacci import pullback_level, ratios, sequence
from leonardo.model import drop_label
from leonardo.prices import HORIZON, read_prices

ROOT = Path(__file__).resolve().parent
RESULTS = ROOT / "results"


def saved(key):
    return json.loads((RESULTS / (key + ".json")).read_text(encoding="utf-8"))


def show_probabilities(ps):
    print("\nEstimated probabilities                Higher on day 5    Down 3% at least once")
    names = [
        "Historical frequency",
        "Trend and volatility",
        "Trend plus Fibonacci",
        "Trend plus 40% and 60%",
    ]
    for model, label in zip(MODELS, names):
        print(f"{label:37} {ps['higher'][model]:>15.1%}   {ps['drop'][model]:>20.1%}")
    print("Both outcomes can occur in one window. These are experimental estimates.")


def show_event(e):
    name = UNIVERSE[e["ticker"]]
    print(f"\n{name}  |  {e['observed']}  |  USD close {e['close']:.2f}")
    print(f"Low {e['low']:.2f} on {e['low_date']}. High {e['high']:.2f} on {e['high_date']}.")
    print(
        f"Level = {e['high']:.2f} - {e['fraction']:.3f} x ({e['high']:.2f} - {e['low']:.2f}) = {e['level']:.2f}"
    )
    print("Historical replay fitted on outcomes completed before this date.")
    show_probabilities(e["predictions"])


def reveal(e):
    print("\nChanges from the observation close")
    for n, move in enumerate(e["path_pct"][1:], 1):
        print(f"  Session {n}  {move:+.2f}%")
    print(f"Final close on {e['check']} was {e['later_close']:.2f} ({e['change_pct']:+.2f}%).")
    print("At least one 3% closing decline?", "Yes" if e["drop_3pct"] else "No")


def study():
    summary = saved("summary")
    print("\nLEONARDO'S LEDGER\nEight US listings | January 2022 through December 29, 2026")
    print("\nFirst approaches after a rise. A recovery = a higher close five sessions later.")
    print("Band       Fibonacci     40% / 60%    Same stock and date")
    for band, row in summary["events"].items():
        a, b = [row[k] for k in LEVELS]
        counts = [f"{s['higher']}/{s['n']}" for s in (a, b)]
        print(f"{float(band):5.2%}      {counts[0]:10}    {counts[1]:10}   {row['same_dates']:4d}")
    data = saved("events")["0.005"]
    print("\nAt a 0.50% band                    Higher / total")
    print(f"{'Company':23}  Fibonacci    40% / 60%")
    for ticker, name in UNIVERSE.items():
        row = [summarize_events([r for r in data[k] if r["ticker"] == ticker]) for k in LEVELS]
        print(f"{name:23}  " + "       ".join(f"{v['higher']:2d}/{v['n']:2d}" for v in row))
    a = summary["events"]["0.005"]["Fibonacci"]
    b = summary["events"]["0.005"]["Round"]
    print(
        f"\nBoth of the next two closes were above the observation close for "
        f"{a['two_higher']}/{a['n']} Fibonacci entries and {b['two_higher']}/{b['n']} round entries."
    )
    grid = saved("grid")
    better = sum(g["higher"] * a["n"] >= a["higher"] * g["n"] for g in grid)
    print(
        f"{better} of {len(grid)} alternative pairs matched or exceeded the Fibonacci recovery rate."
    )
    print("\nSeparate model test | January 2024 to December 2026")
    print("Mean squared probability errors (lower is better)")
    print("Model            Higher on day 5    Down 3% at least once")
    for k in MODELS:
        ys = [summary["scores"][t][k]["brier"] for t in TARGETS]
        print(f"{k:17} {ys[0]:13.4f}   {ys[1]:20.4f}")
    print("\nTrend alone had smaller errors than trend with Fibonacci for both targets.")
    print("Start a blind replay with python ledger.py --case TSLA 2026-06-10")
    print("List all nine cases with python ledger.py --list")


def score_entry(entry, days, closes):
    """Score a saved forecast against the next five supplied closes without refitting."""
    snap = entry["snapshot"]
    if entry["horizon"] != HORIZON:
        raise ValueError("The entry must be a five-session forecast.")
    observed = date.fromisoformat(snap["as_of"])
    if observed not in days:
        raise ValueError("The source must include the original observation date.")
    i = days.index(observed)
    if abs(closes[i] - snap["close"]) > 1e-6:
        raise ValueError("Original close differs. Check the ticker and split adjustments.")
    if i + HORIZON >= len(days):
        raise ValueError("This entry needs five more completed sessions after the forecast date.")
    y = {"higher": int(closes[i + HORIZON] > closes[i]), "drop": drop_label(closes, i)}
    errors = {}
    for t in TARGETS:
        probs = entry["probabilities"][t]
        if not all(0 <= probs[k] <= 1 for k in MODELS):
            raise ValueError("Saved probability outside the valid range.")
        errors[t] = {k: (probs[k] - y[t]) ** 2 for k in MODELS}
    return {
        "day": str(observed),
        "check": str(days[i + HORIZON]),
        "y": y,
        "errors": errors,
        "change_pct": 100 * (closes[i + HORIZON] / closes[i] - 1),
    }


def show_score(entry, result):
    print(
        f"{entry['symbol']} from {result['day']} to {result['check']}, change {result['change_pct']:+.2f}%"
    )
    print("Higher on day 5?", "Yes" if result["y"]["higher"] else "No")
    print("At least one 3% closing decline?", "Yes" if result["y"]["drop"] else "No")
    print("Squared errors for this forecast. Smaller is better.")
    for k in MODELS:
        print(
            f"{k:12}  Higher {result['errors']['higher'][k]:.4f}    Drop {result['errors']['drop'][k]:.4f}"
        )
    print("Compare many forecasts before drawing conclusions.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group()
    action.add_argument(
        "--explain", action="store_true", help="Show the Fibonacci ratios and the Tesla calculation"
    )
    action.add_argument(
        "--list", action="store_true", help="List the cases without revealing outcomes"
    )
    action.add_argument("--case", nargs=2, metavar=("SYMBOL", "YYYY-MM-DD"))
    action.add_argument("--ticker", help="Run both forecasts on a US ticker via Stock Analysis")
    action.add_argument("--csv", type=Path, help="Run both forecasts on a Date,Close CSV")
    action.add_argument(
        "--rebuild",
        type=Path,
        metavar="NEW_DIR",
        help="Re-run the historical study in a new folder",
    )
    parser.add_argument(
        "--score", type=Path, help="Score a previous JSON entry using --ticker or --csv"
    )
    parser.add_argument(
        "--prices", type=Path, help="With --rebuild, folder holding eight SYMBOL.csv files"
    )
    parser.add_argument("--end", type=date.fromisoformat, help="Last date for a ticker or CSV")
    parser.add_argument(
        "--c", action="store_true", help="Use compiled levels.c for numerical features"
    )
    parser.add_argument(
        "--reveal", action="store_true", help="Show the case outcome without pausing"
    )
    parser.add_argument("--out", type=Path, help="New JSON file for a paper forecast")
    args = parser.parse_args()
    if args.score and (not (args.ticker or args.csv) or args.out or args.c):
        parser.error("Use --score with --ticker or --csv. Omit --c and --out.")
    if args.prices and not args.rebuild:
        parser.error("--prices requires --rebuild.")
    if args.reveal and not args.case:
        parser.error("--reveal requires --case.")
    if (args.end or args.out) and not (args.ticker or args.csv):
        parser.error("--end and --out require --ticker or --csv.")
    if args.c and not (args.ticker or args.csv or args.rebuild):
        parser.error("--c only applies to a new calculation.")
    try:
        if args.explain:
            print("Start with 1 and 1. Add the last two numbers to get the next one.")
            print(*sequence(), sep=", ")
            print("Take 34 / 89 and 55 / 89, rounded to one decimal percent.")
            example = next(
                e for e in saved("cases") if e["ticker"] == "TSLA" and e["observed"] == "2026-06-10"
            )
            print("Tesla on June 10, 2026. Give back a fraction of the rise.")
            for ratio in ratios():
                lo, hi = example["low"], example["high"]
                price = pullback_level(lo, hi, ratio)
                print(f"{ratio:.1%}  {hi:.2f} - {ratio:.3f} x ({hi:.2f} - {lo:.2f}) = {price:.2f}")
            print("The close was 381.59. Try python ledger.py --case TSLA 2026-06-10")
        elif args.list:
            for e in saved("cases"):
                print(f"{e['ticker']:6} {e['observed']}   {e['fraction']:.1%} pullback")
        elif args.case:
            sym, day = args.case
            case = next(
                (e for e in saved("cases") if e["ticker"] == sym.upper() and e["observed"] == day),
                None,
            )
            if case is None:
                parser.error("No saved case for that stock and date. Try --list.")
            show_event(case)
            if not args.reveal:
                try:
                    input("\nMake your call. Press Enter to reveal the following five sessions. ")
                except EOFError:
                    print("Use --reveal to see the result in a non-interactive terminal.")
                    return
            reveal(case)
        elif args.rebuild:
            if args.rebuild.exists():
                parser.error("Choose a new destination so an existing study stays intact.")
            data = run(args.prices, load_native() if args.c else features)
            export(data, args.rebuild)
            print(f"Saved {args.rebuild}. See summary.json for the new scores.")
        elif args.ticker or args.csv:
            if args.csv:
                name = args.csv.stem
                d, p = read_prices(
                    args.csv.read_text(encoding="utf-8-sig"), date.min, args.end or date.max
                )
            else:
                name = args.ticker.strip().upper()
                d, p = company_history(name, args.end)
            # Match the start of the fixed case series when the provider still has those dates.
            if args.ticker:
                series = [(day, price) for day, price in zip(d, p) if day >= START]
                if not series:
                    raise ValueError("No history from 2022 onwards for this ticker and date.")
                d, p = map(list, zip(*series))
            if args.score:
                entry = json.loads(args.score.read_text(encoding="utf-8"))
                if entry["symbol"].upper() != name.upper():
                    raise ValueError("Ticker or CSV filename does not match the saved forecast.")
                show_score(entry, score_entry(entry, d, p))
                return
            snap = current_levels(d, p)
            print(f"Input from {d[0]} to {d[-1]}, {len(d)} sessions.")
            show_snapshot(name, snap)
            preds = make_prediction(d, p, load_native() if args.c else features)
            show_probabilities(preds)
            if args.out:
                entry = {
                    "symbol": name,
                    "snapshot": snap,
                    "probabilities": preds,
                    "horizon": 5,
                    "training_series_start": str(d[0]),
                }
                with args.out.open("x", encoding="utf-8") as f:
                    json.dump(entry, f, indent=2, allow_nan=False)
                print("Saved a dated entry. Review it after five completed sessions.")
        else:
            study()
    except (ValueError, OSError, ImportError, IndexError, KeyError, TypeError, AttributeError) as e:
        parser.exit(1, f"Unable to run. {e}\nSee README.md for data and setup instructions.\n")


if __name__ == "__main__":
    main()
