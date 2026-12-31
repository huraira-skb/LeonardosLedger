"""Additional comparisons. These are sensitivity checks, not p-values."""

from collections import defaultdict
from random import Random
from statistics import mean


def grid_summary(rows):
    counts = [x["higher"] / x["n"] for x in rows if x["n"]]
    return {
        "pairs": len(counts),
        "lowest": min(counts),
        "highest": max(counts),
        "mean": mean(counts),
    }


def paired_month_check(records, target, repeats=10000, seed=2709):
    """Resample full forecast-origin months, retaining all tickers together.
    Returns an approximate sensitivity range for Brier(Fibonacci) - Brier(Trend).
    Assumes exchangeable months and omits parameter refitting uncertainty.
    """
    groups = defaultdict(list)
    for r in records:
        if r["target"] == target:
            groups[r["day"][:7]].append((r["Fibonacci"] - r["y"]) ** 2 - (r["Trend"] - r["y"]) ** 2)
    blocks = [(sum(groups[k]), len(groups[k])) for k in sorted(groups)]
    rng = Random(seed)
    resamples = []
    for _ in range(repeats):
        sample = rng.choices(blocks, k=len(blocks))
        resamples.append(sum(x for x, n in sample) / sum(n for x, n in sample))
    resamples.sort()
    return {
        "months": len(blocks),
        "repeats": repeats,
        "seed": seed,
        "mean_delta": sum(x for x, n in blocks) / sum(n for x, n in blocks),
        "p025": resamples[int(0.025 * repeats)],
        "p975": resamples[int(0.975 * repeats) - 1],
    }
