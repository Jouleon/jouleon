#!/usr/bin/env python3
"""Oracle for measurement/sinc3-tone: a tone A·sin(2πft) through N = 3 moving averages over
T = 1/f_data. Each average multiplies a tone by sin(πfT)/(πfT) and delays it by T/2, so the
sample at t is A·sinc(fT)³·sin(2πf(t − 1.5·T)); checked here against a direct numerical triple
integral of the tone (scipy). Response zeros at k·f_data, LSB = (v_max − v_min)/2^bits,
quantisation noise LSB/√12.

Usage: python3 tests/reference/measurement/sinc3-tone/oracle.py  (exit 0 = case.json agrees)
"""

import math
import sys
from pathlib import Path

from scipy import integrate

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import oracle_util  # noqa: E402


def compute(inp: dict) -> dict:
    sig, conv = inp["signal"], inp["converter"]
    x = sig["x"]
    h = sig["h"]
    # The tone: amplitude and frequency from two samples is fragile; the case states them.
    a, f = 1.0, 2.3e3
    assert abs(x[1] - a * math.sin(2 * math.pi * f * h)) < 1e-14
    fd, n = conv["f_data"], conv["sinc_order"]
    t_per = 1.0 / fd
    u = math.pi * f * t_per
    g = (math.sin(u) / u) ** n
    t_end = sig["t0"] + (len(x) - 1) * h
    times, values = [], []
    t = sig["t0"] + n * t_per
    while t <= t_end * (1 + 1e-12):
        times.append(t)
        values.append(a * g * math.sin(2 * math.pi * f * (t - n * t_per / 2)))
        t += t_per
    # Independent check of the first sample: triple moving average as a direct integral.
    t0 = times[0]
    tone = lambda s: a * math.sin(2 * math.pi * f * s)  # noqa: E731
    avg1 = lambda s: integrate.quad(tone, s - t_per, s, epsabs=0, epsrel=1e-11)[0] / t_per  # noqa: E731
    avg2 = lambda s: integrate.quad(avg1, s - t_per, s, epsabs=0, epsrel=1e-11)[0] / t_per  # noqa: E731
    avg3 = integrate.quad(avg2, t0 - t_per, t0, epsabs=0, epsrel=1e-11)[0] / t_per
    assert abs(avg3 - values[0]) < 1e-9, (avg3, values[0])
    lsb = (conv["v_max"] - conv["v_min"]) / 2 ** conv["bits"]
    response = []
    for fq in inp["frequencies"]:
        uq = math.pi * fq * t_per
        response.append({"gain": abs(math.sin(uq) / uq) ** n})
    return {
        "samples_total": len(times),
        "times_s": times,
        "values_v": values,
        "lsb_v": lsb,
        "quantization_noise_rms_v": lsb / math.sqrt(12),
        "group_delay_s": n * t_per / 2,
        "response": response,
    }


if __name__ == "__main__":
    oracle_util.run(__file__, compute, rel_tol=1e-9, abs_tol=1e-9)
