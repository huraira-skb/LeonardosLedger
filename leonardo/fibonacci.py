"""Turn a sequence of counts into the retracement ratios used by the study."""

from math import isfinite


def sequence(length=11):
    """Return the first length terms beginning 1, 1."""
    if not isinstance(length, int) or length < 1:
        raise ValueError("Provide a positive number of terms.")
    values = [1, 1]
    while len(values) < length:
        values.append(values[-1] + values[-2])
    return tuple(values[:length])


def ratios():
    """Return 34/89 and 55/89 rounded to the conventional trading levels."""
    numbers = sequence()
    return tuple(round(value / numbers[-1], 3) for value in numbers[-3:-1])


def pullback_level(low, high, ratio):
    """After a rise, subtract the chosen fraction of the gain from the high."""
    if not all(map(isfinite, (low, high, ratio))) or not (0 < low < high and 0 <= ratio <= 1):
        raise ValueError("Require 0 < low < high and a fraction between 0 and 1.")
    return high - ratio * (high - low)
