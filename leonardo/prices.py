"""Read daily closing prices. Reject duplicate dates and invalid values."""

import csv
import math
from datetime import date
from io import StringIO

LOOKBACK, HORIZON = 60, 5


def read_prices(text, start, end):
    """Accept an ordinary Date,Close CSV or a single-series FRED download."""
    reader = csv.DictReader(StringIO(text.lstrip("\ufeff")))
    keys = {k.strip().lower(): k for k in reader.fieldnames or []}
    day = keys.get("date") or keys.get("observation_date")
    price = keys.get("close")
    if not price and day and day.strip().lower() == "observation_date" and len(keys) == 2:
        price = next(k for k in keys.values() if k != day)
    if not day or not price:
        raise ValueError("Expected Date,Close or a two-column FRED file.")
    values = {}
    for row in reader:
        raw = (row[price] or "").strip()
        if raw in ("", ".", "NA", "null"):
            continue
        stamp = date.fromisoformat((row[day] or "").strip())
        if start <= stamp <= end:
            x = float(raw)
            if not math.isfinite(x) or x <= 0 or stamp in values:
                raise ValueError(f"Duplicate date or invalid close on {stamp}")
            values[stamp] = x
    if len(values) < LOOKBACK + HORIZON + 1:
        raise ValueError("Need at least 66 valid closing prices within the date range.")
    days = sorted(values)
    return days, [values[d] for d in days]
