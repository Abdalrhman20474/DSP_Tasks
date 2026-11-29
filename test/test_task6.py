"""
Automated Test Suite for DSP Task 6 (Correlation & Time Delay Analysis).

Tests:
1. Point 1 - Normalized Cross-Correlation (same length, periodic):
   - Compares against Task6/Point1 Correlation/CorrOutput.txt via Compare_Signals
2. Point 1b - Normalized Autocorrelation:
   - Verifies peak at lag 0 is 1.0 and circular symmetry r[j] == r[N - j]
3. Point 2 - Normalized Cross-Correlation (different lengths, periodic):
   - Compares against Task6/Correlation (different length)/CorrOutput.txt via Compare_Signals
4. Point 3 - Time Delay Analysis (Farouk Part):
   - Positive delayed periodic signal (exact lag & delay = lag * Ts)
   - Inverted (negatively correlated) delayed signal (abs peak detection)
   - Zero-delay identical signals (lag = 0, delay = 0.0)
   - Input validation (Ts <= 0 raises ValueError)
"""

import os
import sys

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

T6_POINT1_DIR = os.path.join(ROOT_DIR, "Task6", "Point1 Correlation")
T6_DIFFLEN_DIR = os.path.join(ROOT_DIR, "Task6", "Correlation (different length)")
if T6_POINT1_DIR not in sys.path:
    sys.path.insert(0, T6_POINT1_DIR)

from CompareSignal import Compare_Signals  # type: ignore
from file_io import read_signal
from signal_model import Signal
from correlation import normalized_cross_correlation, time_delay_analysis


def test_cross_correlation_same_length():
    print("\n--- 1. Testing Normalized Cross-Correlation (Same Length, Periodic) ---")
    s1 = read_signal(os.path.join(T6_POINT1_DIR, "Corr_input signal1.txt"))
    s2 = read_signal(os.path.join(T6_POINT1_DIR, "Corr_input signal2.txt"))
    out_file = os.path.join(T6_POINT1_DIR, "CorrOutput.txt")

    res = normalized_cross_correlation(s1, s2)
    exp = read_signal(out_file)

    Compare_Signals(out_file, res.indices, res.amplitudes)

    assert len(res.amplitudes) == len(exp.amplitudes), "Length mismatch"
    max_err = max(abs(a - b) for a, b in zip(res.amplitudes, exp.amplitudes))
    assert max_err < 0.01, f"Max diff too large: {max_err}"
    print(f"[PASS] Cross-Correlation (Same Length): Passed! (Max diff: {max_err:.6f})")


def test_autocorrelation():
    print("\n--- 2. Testing Normalized Autocorrelation ---")
    s1 = read_signal(os.path.join(T6_POINT1_DIR, "Corr_input signal1.txt"))
    res = normalized_cross_correlation(s1)

    assert abs(res.amplitudes[0] - 1.0) < 1e-9, f"Expected peak 1.0 at lag 0, got {res.amplitudes[0]}"
    n = len(res.amplitudes)
    for j in range(1, n):
        assert abs(res.amplitudes[j] - res.amplitudes[n - j]) < 1e-9, (
            f"Autocorrelation not symmetric at j={j}: {res.amplitudes[j]} != {res.amplitudes[n - j]}"
        )
    print(f"[PASS] Autocorrelation: Peak at lag 0 = {res.amplitudes[0]:.4f}, symmetric for all lags!")


def test_cross_correlation_different_length():
    print("\n--- 3. Testing Normalized Cross-Correlation (Different Lengths, Periodic) ---")
    s1 = read_signal(os.path.join(T6_DIFFLEN_DIR, "Corr_input signal1.txt"))
    s2 = read_signal(os.path.join(T6_DIFFLEN_DIR, "Corr_input signal2.txt"))
    out_file = os.path.join(T6_DIFFLEN_DIR, "CorrOutput.txt")

    res = normalized_cross_correlation(s1, s2)
    exp = read_signal(out_file)

    Compare_Signals(out_file, res.indices, res.amplitudes)

    assert len(res.amplitudes) == len(exp.amplitudes), "Length mismatch"
    max_err = max(abs(a - b) for a, b in zip(res.amplitudes, exp.amplitudes))
    assert max_err < 0.01, f"Max diff too large: {max_err}"
    print(f"[PASS] Cross-Correlation (Different Lengths): Passed! (Max diff: {max_err:.6f})")


def test_time_delay_analysis():
    print("\n--- 4. Testing Time Delay Analysis (Point 3 - Farouk Part) ---")
    # Case A: Signal 2 is Signal 1 delayed by 2 samples (periodic, N=6), Ts = 0.01 s -> Delay = 0.02 s
    x1 = [1.0, 2.0, 3.0, 4.0, 0.0, 0.0]
    x2_delayed_2 = [0.0, 0.0, 1.0, 2.0, 3.0, 4.0]
    sig1 = Signal(0, 1, list(range(len(x1))), x1, name="Sig1")
    sig2 = Signal(0, 1, list(range(len(x2_delayed_2))), x2_delayed_2, name="Sig2_Delayed2")

    ts = 0.01
    corr, lag, delay = time_delay_analysis(sig1, sig2, ts)
    assert lag == 2, f"Expected lag=2, got {lag}"
    assert abs(delay - 0.02) < 1e-9, f"Expected delay=0.02, got {delay}"
    assert abs(corr.amplitudes[lag] - 1.0) < 1e-9, f"Expected peak=1.0, got {corr.amplitudes[lag]}"
    print(f"[PASS] Positive Delay Test: lag={lag} samples, delay={delay:.4f} s, peak={corr.amplitudes[lag]:.4f}")

    # Case B: Inverted signal delayed by 3 samples -> Peak = -1.0 at lag = 3
    x2_inv_3 = [-x1[(n - 3) % len(x1)] for n in range(len(x1))]
    sig2_inv = Signal(0, 1, list(range(len(x2_inv_3))), x2_inv_3, name="Sig2_InvDelayed3")

    corr_inv, lag_inv, delay_inv = time_delay_analysis(sig1, sig2_inv, 0.005)
    assert lag_inv == 3, f"Expected lag=3, got {lag_inv}"
    assert abs(delay_inv - 0.015) < 1e-9, f"Expected delay=0.015, got {delay_inv}"
    assert abs(corr_inv.amplitudes[lag_inv] - (-1.0)) < 1e-9, (
        f"Expected peak=-1.0, got {corr_inv.amplitudes[lag_inv]}"
    )
    print(f"[PASS] Inverted Delay Test: lag={lag_inv} samples, delay={delay_inv:.4f} s, peak={corr_inv.amplitudes[lag_inv]:.4f}")

    # Case C: Identical signals -> lag = 0, delay = 0.0 s
    _, lag_zero, delay_zero = time_delay_analysis(sig1, sig1, 0.01)
    assert lag_zero == 0 and delay_zero == 0.0, f"Expected 0 delay, got lag={lag_zero}, delay={delay_zero}"
    print("[PASS] Zero Delay Test: lag=0 samples, delay=0.0000 s")

    # Case D: Invalid Ts <= 0 raises ValueError
    try:
        time_delay_analysis(sig1, sig2, 0.0)
        assert False, "Expected ValueError for Ts=0"
    except ValueError:
        print("[PASS] Validation Test: Ts <= 0 properly raises ValueError")


def main():
    print("=" * 60)
    print("Running DSP Task 6 Test Suite (Correlation & Time Analysis)")
    print("=" * 60)

    test_cross_correlation_same_length()
    test_autocorrelation()
    test_cross_correlation_different_length()
    test_time_delay_analysis()

    print("\n" + "=" * 60)
    print("[SUCCESS] ALL TASK 6 TESTS PASSED WITH 100% ACCURACY!")
    print("=" * 60)


if __name__ == "__main__":
    main()
