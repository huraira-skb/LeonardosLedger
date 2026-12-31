"""Compare each stock's past frequency with three logistic regressions."""

from leonardo.prices import HORIZON

DROP = 0.03
MODELS = {
    "History": (),  # fraction of positive prior outcomes
    "Trend": (0, 1, 2, 3, 4),  # momentum, volatility and range
    "Fibonacci": (0, 1, 2, 3, 4, 5, 6),  # add 38.2% and 61.8% proximity
    "Round": (0, 1, 2, 3, 4, 7, 8),  # add 40% and 60% proximity instead
}


def drop_label(closes, i):
    """Return 1 for a drop, 0 for no drop, None for an unfinished window."""
    if i + HORIZON >= len(closes):
        return None
    future = closes[i + 1 : i + 1 + HORIZON]
    return int(min(future) <= closes[i] * (1 - DROP))


def forecasts(rows, test):
    """Fit only on outcomes that finished strictly before the first forecast."""
    import numpy as np
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler

    first = test[0][0]
    train = [r for r in rows if r[2] and r[2] < first]
    if len(train) < 250:
        raise ValueError("Need at least 250 finished training windows before the first forecast.")
    x = np.asarray([r[1] for r in train])
    y = np.asarray([r[3] for r in train])
    z = np.asarray([r[1] for r in test])
    if y.min() == y.max():
        raise ValueError("Training history needs examples of both outcomes.")
    result = [{} for _ in test]
    for name, cols in MODELS.items():
        if not cols:
            probs = np.full(len(test), y.mean())
        else:
            model = make_pipeline(
                StandardScaler(), LogisticRegression(max_iter=1000, tol=1e-8, C=1.0)
            )
            model.fit(x[:, cols], y)
            probs = model.predict_proba(z[:, cols])[:, 1]
        for record, probability in zip(result, probs):
            record[name] = float(probability)
    return result
