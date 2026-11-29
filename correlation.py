import math
from signal_model import Signal


def _require_time(signal):
    if signal.signal_type != 0:
        raise ValueError(f"'{signal.name}' is not a time-domain signal.")
    if not signal.amplitudes:
        raise ValueError(f"'{signal.name}' is empty.")


def normalized_cross_correlation(a, b=None):
    """Normalized cross-correlation of a and b (b=None -> autocorrelation of a)."""
    _require_time(a)
    auto = b is None
    if auto:
        b = a
    else:
        _require_time(b)

    n1, n2 = len(a.amplitudes), len(b.amplitudes)
    both_periodic = bool(a.is_periodic and b.is_periodic)
    length = n1 if (both_periodic and n1 == n2) else n1 + n2 - 1

    x = list(a.amplitudes) + [0.0] * (length - n1)
    y = list(b.amplitudes) + [0.0] * (length - n2)

    energy = math.sqrt(sum(v * v for v in x) * sum(v * v for v in y))
    if energy == 0:
        raise ValueError("Correlation is undefined: a signal is all zeros.")

    out = [sum(x[n] * y[(n + j) % length] for n in range(length)) / energy
           for j in range(length)]
    name = f"AutoCorr({a.name})" if auto else f"CrossCorr({a.name},{b.name})"
    return Signal(0, int(both_periodic), list(range(length)), out, name=name)


############### Farouk Part #################


def time_delay_analysis(a, b, ts):
    """Estimate the time delay between two periodic signals given sampling period Ts.

    Computes the normalized cross-correlation between `a` and `b`, locates the lag
    where |correlation| reaches its maximum, and computes delay = lag * ts.
    Returns (corr_signal, lag, delay).
    """
    if ts is None or ts <= 0:
        raise ValueError("Sampling period Ts must be greater than 0.")
    corr = normalized_cross_correlation(a, b)
    lag = max(range(len(corr.amplitudes)), key=lambda i: abs(corr.amplitudes[i]))
    delay = lag * ts
    return corr, lag, delay



