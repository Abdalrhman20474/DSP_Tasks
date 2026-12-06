import math
from signal_model import Signal
from time_domain import convolve

FILTER_TYPES = ("Low pass", "High pass", "Band pass", "Band stop")






#choosing window
def choose_window(stop_attenuation):
    """(window name, transition-width constant) from the stop-band attenuation in dB."""
    if stop_attenuation <= 0:
        raise ValueError("Stop-band attenuation must be greater than zero.")
    if stop_attenuation <= 21:
        return "Rectangular", 0.9
    if stop_attenuation <= 44:
        return "Hanning", 3.1
    if stop_attenuation <= 53:
        return "Hamming", 3.3
    if stop_attenuation <= 74:
        return "Blackman", 5.5
    raise ValueError("Stop-band attenuation above 74 dB is not supported by the window method.")






#compute the number of coefficients
def filter_length(constant, transition_norm):
    """Smallest odd N with N >= constant / transition_norm."""
    n = math.ceil(round(constant / transition_norm, 9))
    return n if n % 2 == 1 else n + 1





#The window function
def window_value(name, n, length):
    if name == "Rectangular":
        return 1.0
    if name == "Hanning":
        return 0.5 + 0.5 * math.cos(2 * math.pi * n / length)
    if name == "Hamming":
        return 0.54 + 0.46 * math.cos(2 * math.pi * n / length)
    return (0.42 + 0.5 * math.cos(2 * math.pi * n / (length - 1))
            + 0.08 * math.cos(4 * math.pi * n / (length - 1)))      







#the impluse response
def _sinc_term(f, n):
    """2f * sin(n*w)/(n*w) with w = 2*pi*f; the n = 0 limit is 2f."""
    if n == 0:
        return 2 * f
    w = 2 * math.pi * f
    return 2 * f * math.sin(n * w) / (n * w)


def ideal_response(filter_type, n, f1, f2=None):
    if filter_type == "Low pass":
        return _sinc_term(f1, n)
    if filter_type == "High pass":
        return (1 - 2 * f1) if n == 0 else -_sinc_term(f1, n)
    if filter_type == "Band pass":
        return _sinc_term(f2, n) - _sinc_term(f1, n)
    return (1 - 2 * (f2 - f1)) if n == 0 else _sinc_term(f1, n) - _sinc_term(f2, n)   # Band stop






#designing the filter
def design_fir(filter_type, fs, stop_attenuation, transition_band, fc=None, f1=None, f2=None):
    """Return (h as a Signal, window name, N)."""
    if filter_type not in FILTER_TYPES:
        raise ValueError(f"Unknown filter type '{filter_type}'.")
    if fs <= 0:
        raise ValueError("Sampling frequency must be greater than zero.")
    if transition_band <= 0:
        raise ValueError("Transition band must be greater than zero.")

    two_edges = filter_type in ("Band pass", "Band stop")
    if two_edges:
        if f1 is None or f2 is None:
            raise ValueError("Band filters need both F1 and F2.")
        if not 0 < f1 < f2:
            raise ValueError("Frequencies must satisfy 0 < F1 < F2.")
        edges = (f1, f2)
    else:
        if fc is None:
            raise ValueError("This filter needs a cut-off frequency.")
        if fc <= 0:
            raise ValueError("Cut-off frequency must be greater than zero.")
        edges = (fc,)
    if max(edges) + transition_band / 2 >= fs / 2 and filter_type != "High pass":
        raise ValueError("Frequencies plus half the transition band must stay below Fs/2.")

    half = transition_band / 2
    if filter_type == "Low pass":
        adj = (fc + half) / fs, None
    elif filter_type == "High pass":
        adj = (fc - half) / fs, None
        if adj[0] <= 0:
            raise ValueError("Cut-off minus half the transition band must be positive.")
    elif filter_type == "Band pass":
        adj = (f1 - half) / fs, (f2 + half) / fs
    else:
        adj = (f1 + half) / fs, (f2 - half) / fs
    if two_edges and not 0 < adj[0] < adj[1] < 0.5:
        raise ValueError("The adjusted band edges are not valid; check F1, F2 and the transition band.")

    name, constant = choose_window(stop_attenuation)
    length = filter_length(constant, transition_band / fs)
    half_len = (length - 1) // 2

    indices = list(range(-half_len, half_len + 1))
    coeffs = [ideal_response(filter_type, n, adj[0], adj[1]) * window_value(name, n, length)
              for n in indices]
    h = Signal(0, 0, indices, coeffs, name=f"FIR {filter_type} h(n)")
    return h, name, length


############### Farouk Part #################


def apply_filter(signal, h):
    """Apply FIR filter h(n) to input time-domain signal x(n) via convolution."""
    filtered = convolve(signal, h)
    filtered.name = f"Filtered({signal.name}, {h.name})"
    return filtered


def save_coefficients(h, path):
    """Save FIR filter coefficients h(n) to a text file in standard DSP format."""
    with open(path, "w", encoding="utf-8") as f:
        f.write(f"{h.signal_type}\n")
        f.write(f"{h.is_periodic}\n")
        f.write(f"{len(h.amplitudes)}\n")
        for idx, coeff in zip(h.indices, h.amplitudes):
            f.write(f"{int(idx)} {coeff}\n")


def read_filter_specs(path):
    """Read a 'Filter Specifications.txt' file into a dict ready for design_fir(**spec)."""
    key_map = {
        "filtertype": "filter_type",
        "fs": "fs",
        "stopbandattenuation": "stop_attenuation",
        "transitionband": "transition_band",
        "fc": "fc",
        "f1": "f1",
        "f2": "f2",
    }
    spec = {}
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or "=" not in line:
                continue
            raw_key, raw_val = line.split("=", 1)
            norm_key = raw_key.strip().lower()
            val = raw_val.strip()
            if norm_key not in key_map:
                continue
            mapped = key_map[norm_key]
            spec[mapped] = val if mapped == "filter_type" else float(val)

    required = ("filter_type", "fs", "stop_attenuation", "transition_band")
    missing = [k for k in required if k not in spec]
    if missing:
        raise ValueError(f"Missing filter specification fields in '{path}': {', '.join(missing)}")
    return spec

