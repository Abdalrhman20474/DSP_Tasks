"""
Automated Test Suite for DSP Task 7 (FIR Filtering).

Tests all 8 official college test cases in Task7/FIR test cases/ by reading each
Filter Specifications.txt via read_filter_specs (Farouk Part), designing the filter
via design_fir, applying it via apply_filter (Farouk Part), and saving/reloading
coefficients via save_coefficients (Farouk Part):
1. Testcase 1: Low-pass FIR coefficients (LPFCoefficients.txt)
2. Testcase 2: Low-pass filtered ECG signal (ecg_low_pass_filtered.txt)
3. Testcase 3: High-pass FIR coefficients (HPFCoefficients.txt)
4. Testcase 4: High-pass filtered ECG signal (ecg_high_pass_filtered.txt)
5. Testcase 5: Band-pass FIR coefficients (BPFCoefficients.txt)
6. Testcase 6: Band-pass filtered ECG signal (ecg_band_pass_filtered.txt)
7. Testcase 7: Band-stop FIR coefficients (BSFCoefficients.txt)
8. Testcase 8: Band-stop filtered ECG signal (ecg_band_stop_filtered.txt)
9. Save & Reload Coefficients (Farouk Part): save_coefficients -> read_signal roundtrip
"""

import os
import sys
import tempfile

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

T7_DIR = os.path.join(ROOT_DIR, "Task7", "FIR test cases")
if T7_DIR not in sys.path:
    sys.path.insert(0, T7_DIR)

from CompareSignal import Compare_Signals  # type: ignore
from file_io import read_signal
from fir import design_fir, apply_filter, save_coefficients, read_filter_specs


def _check_match(label, expected_path, actual_signal):
    Compare_Signals(expected_path, actual_signal.indices, actual_signal.amplitudes)
    exp = read_signal(expected_path)
    assert len(actual_signal.indices) == len(exp.indices), f"{label}: length mismatch"
    assert [int(i) for i in actual_signal.indices] == [int(i) for i in exp.indices], f"{label}: indices mismatch"
    max_err = max(abs(a - b) for a, b in zip(actual_signal.amplitudes, exp.amplitudes))
    assert max_err < 0.01, f"{label}: max error too large ({max_err})"
    print(f"[PASS] {label}: Passed! (N={len(actual_signal.amplitudes)}, Max diff={max_err:.6f})")


def test_all_fir_cases():
    cases = [
        # (label, tc_folder, expected_file, input_sig)
        ("Testcase 1 (LPF Coeffs)", "Testcase 1", "LPFCoefficients.txt", None),
        ("Testcase 2 (LPF ECG)",    "Testcase 2", "ecg_low_pass_filtered.txt", "ecg400.txt"),
        ("Testcase 3 (HPF Coeffs)", "Testcase 3", "HPFCoefficients.txt", None),
        ("Testcase 4 (HPF ECG)",    "Testcase 4", "ecg_high_pass_filtered.txt", "ecg400.txt"),
        ("Testcase 5 (BPF Coeffs)", "Testcase 5", "BPFCoefficients.txt", None),
        ("Testcase 6 (BPF ECG)",    "Testcase 6", "ecg_band_pass_filtered.txt", "ecg400.txt"),
        ("Testcase 7 (BSF Coeffs)", "Testcase 7", "BSFCoefficients.txt", None),
        ("Testcase 8 (BSF ECG)",    "Testcase 8", "ecg_band_stop_filtered.txt", "ecg400.txt"),
    ]

    for label, folder, exp_fn, in_fn in cases:
        print(f"\n--- {label} ---")
        spec_path = os.path.join(T7_DIR, folder, "Filter Specifications.txt")
        spec = read_filter_specs(spec_path)
        h, wname, n = design_fir(**spec)

        assert n % 2 == 1, f"{label}: N must be odd (got {n})"
        for i in range(len(h.amplitudes) // 2):
            assert abs(h.amplitudes[i] - h.amplitudes[-1 - i]) < 1e-9, f"{label}: coefficients not symmetric!"

        print(f"Specs={spec} -> Window={wname}, N={n} (odd & symmetric verified)")
        exp_path = os.path.join(T7_DIR, folder, exp_fn)
        if in_fn is None:
            _check_match(label, exp_path, h)
        else:
            sig = read_signal(os.path.join(T7_DIR, folder, in_fn))
            filtered = apply_filter(sig, h)
            _check_match(label, exp_path, filtered)


def test_save_coefficients():
    print("\n--- 9. Testing save_coefficients (Farouk Part) ---")
    spec = read_filter_specs(os.path.join(T7_DIR, "Testcase 1", "Filter Specifications.txt"))
    h, _, _ = design_fir(**spec)
    with tempfile.NamedTemporaryFile(mode="w", suffix=".txt", delete=False) as tmp:
        tmp_path = tmp.name
    try:
        save_coefficients(h, tmp_path)
        reloaded = read_signal(tmp_path)
        assert [int(i) for i in reloaded.indices] == [int(i) for i in h.indices], "Saved indices mismatch"
        max_err = max(abs(a - b) for a, b in zip(reloaded.amplitudes, h.amplitudes))
        assert max_err < 1e-9, f"Saved amplitudes mismatch: {max_err}"
        Compare_Signals(os.path.join(T7_DIR, "Testcase 1", "LPFCoefficients.txt"),
                        reloaded.indices, reloaded.amplitudes)
        print(f"[PASS] save_coefficients: Saved & reloaded cleanly! (Max diff={max_err:.2e})")
    finally:
        if os.path.exists(tmp_path):
            os.remove(tmp_path)


def main():
    print("=" * 60)
    print("Running DSP Task 7 Test Suite (FIR Filters)")
    print("=" * 60)

    test_all_fir_cases()
    test_save_coefficients()

    print("\n" + "=" * 60)
    print("[SUCCESS] ALL 9 TASK 7 TESTS PASSED WITH 100% ACCURACY!")
    print("=" * 60)


if __name__ == "__main__":
    main()
