"""Daily features use only the 60 closes ending at the forecast date."""

import ctypes as ct
import sys
from math import sqrt
from pathlib import Path

from leonardo.fibonacci import ratios
from leonardo.prices import LOOKBACK

FIB = ratios()
ROUND = (0.40, 0.60)
WIDTH = 0.05


def features(window):
    """Five trend/range features and two additional pairs of proximity scores."""
    if len(window) != LOOKBACK:
        raise ValueError("Pass exactly 60 closes.")
    last = window[-1]
    returns = [window[i] / window[i - 1] - 1 for i in range(-20, 0)]
    total = 0.0
    for r in returns:
        total += r
    mean = total / 20
    squares = 0.0
    for r in returns:
        deviation = r - mean
        squares += deviation * deviation
    volatility = sqrt(squares / 20)
    # Most recent occurrence wins when the high or low is repeated.
    reverse = window[::-1]
    high, low = max(window), min(window)
    if high == low:
        return [0.0] * 9
    sign = 1 if reverse.index(high) < reverse.index(low) else -1
    position = (last - low) / (high - low)
    depth = 1 - position if sign == 1 else position
    base = [last / window[-6] - 1, last / window[-21] - 1, volatility, 2 * position - 1, sign]
    # A triangular signal, positive after a rise and negative after a decline.
    # The regression learns its coefficient, including its sign.
    near = [sign * max(0.0, 1 - abs(depth - level) / WIDTH) for level in FIB + ROUND]
    return base + near


def load_native():
    suffix = {"win32": ".dll", "darwin": ".dylib"}.get(sys.platform, ".so")
    library = ct.CDLL(str(Path(__file__).resolve().with_name("levels" + suffix)))
    calculate = library.calculate_features
    calculate.argtypes = [
        ct.POINTER(ct.c_double),
        ct.POINTER(ct.c_double),
        ct.c_double,
        ct.POINTER(ct.c_double),
    ]
    calculate.restype = None
    levels = (ct.c_double * 4)(*(FIB + ROUND))

    def native(window):
        if len(window) != LOOKBACK:
            raise ValueError("Pass exactly 60 closes.")
        output = (ct.c_double * 9)()
        calculate((ct.c_double * 60)(*window), levels, WIDTH, output)
        return list(output)

    return native
