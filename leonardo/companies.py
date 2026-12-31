"""Company examples for Leonardo's Ledger. The level scan needs only Python."""

import json
import re
from datetime import date, datetime, timedelta, timezone
from urllib.request import Request, urlopen

from leonardo.features import FIB
from leonardo.fibonacci import pullback_level
from leonardo.prices import HORIZON, LOOKBACK, read_prices

TOLERANCE = 0.005
MIN_RISE = 0.05


def company_history(symbol, end=None):
    symbol = symbol.strip().upper()
    if not re.fullmatch("[A-Z]{1,6}", symbol):
        raise ValueError("Use a US listing with a simple ticker such as AAPL or MSFT.")
    # Exclude the current UTC day, which may contain a partial session.
    cap = datetime.now(timezone.utc).date() - timedelta(days=1)
    url = f"https://api.stockanalysis.com/api/symbol/s/{symbol}/history?range=5Y&period=Daily"
    try:
        request = Request(
            url,
            headers={
                "User-Agent": "LeonardosLedger/1.0 (educational stock analysis)",
                "Accept": "application/json",
            },
        )
        with urlopen(request, timeout=30) as response:
            payload = json.load(response)
        if payload.get("status") != 200 or not payload["data"]:
            raise ValueError("No data returned")
        records = [f"{date.fromisoformat(r['t'])},{float(r['c'])}" for r in payload["data"]]
    except (OSError, KeyError, TypeError, ValueError, AttributeError) as e:
        raise ValueError("Stock history unavailable. Try --csv prices.csv instead.") from e
    return read_prices("Date,Close\n" + "\n".join(records), date.min, min(end or cap, cap))


def swing(closes, i):
    """Use exactly 60 closing prices ending at i. Most recent extreme wins ties."""
    if i < LOOKBACK - 1 or i >= len(closes):
        raise ValueError("A swing needs a complete 60-session window.")
    w = closes[i + 1 - LOOKBACK : i + 1]
    low = i - w[::-1].index(min(w))
    high = i - w[::-1].index(max(w))
    return low, high


def current_levels(days, closes):
    a, b = swing(closes, len(closes) - 1)
    low, high = closes[a], closes[b]
    levels = {}
    if high > low:
        for q in FIB:
            levels[f"{q:.1%}"] = pullback_level(low, high, q) if a < b else low + q * (high - low)
    return {
        "as_of": str(days[-1]),
        "close": closes[-1],
        "low_date": str(days[a]),
        "low": low,
        "high_date": str(days[b]),
        "high": high,
        "direction": "flat" if a == b else ("pullback from high" if a < b else "recovery from low"),
        "levels": levels,
    }


def first_approaches(days, closes, start, ratios=FIB, tolerance=TOLERANCE):
    """Detect with information available at i. Only then measure the next 5 closes."""
    found = []
    for i in range(LOOKBACK - 1, len(days) - HORIZON):
        if days[i] < start:
            continue
        low, high = swing(closes, i)
        lo, hi = closes[low], closes[high]
        if not low < high < i or hi < lo * (1 + MIN_RISE):
            continue
        for q in ratios:
            level = pullback_level(lo, hi, q)
            if abs(closes[i] / level - 1) > tolerance:
                continue
            if min(closes[high:i]) <= level * (1 + tolerance):
                continue
            later = closes[i + 1 : i + 1 + HORIZON]
            found.append(
                {
                    "low_date": str(days[low]),
                    "low": lo,
                    "high_date": str(days[high]),
                    "high": hi,
                    "fraction": q,
                    "level": round(level, 8),
                    "observed": str(days[i]),
                    "close": closes[i],
                    "check": str(days[i + HORIZON]),
                    "later_close": later[-1],
                    "change_pct": round(100 * (later[-1] / closes[i] - 1), 5),
                    "two_higher": min(later[:2]) > closes[i],
                    "drop_3pct": min(later) <= closes[i] * 0.97,
                }
            )
    return found


def show_snapshot(name, snap):
    print(f"\n{name} on {snap['as_of']} | Close {snap['close']:.2f}")
    print(
        f"60 sessions | Low {snap['low']:.2f} ({snap['low_date']}) | High {snap['high']:.2f} ({snap['high_date']})"
    )
    print(
        snap["direction"].capitalize(),
        " | ".join(f"{q} = {v:.2f}" for q, v in snap["levels"].items()),
    )
