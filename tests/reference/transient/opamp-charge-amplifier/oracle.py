#!/usr/bin/env python3
"""Oracle for transient/opamp-charge-amplifier: charge amplifier with an ideal amplifier (#303).

Expected values: the closed form of R_f·C_f·dv/dt + v = −R_f·C_s·dV/dt with v_out(0) = 0
(phasor solution plus the decaying start transient).

Self-check without the virtual ground: the amplifier has a finite gain A (v_out = −A·v_n).
With u = v_out − v_n (voltage of C_f) the node equation of n is
(C_f + C_s/(1 + A))·du/dt = −u/R_f − C_s·dV/dt, solved exactly with the matrix exponential
(source as an oscillator state) for A = 1e6 and 1e10: the values converge to the closed form.

Usage: python3 tests/reference/transient/opamp-charge-amplifier/oracle.py  (exit 0 = case.json agrees)
"""

import sys
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).resolve().parents[2])]
import numpy as np  # noqa: E402
import oracle_util  # noqa: E402
from scipy import linalg  # noqa: E402


def closed_form(v_peak, w, c_s, c_f, r_f, ts):
    """v_out at the times ts."""
    tau = r_f * c_f
    x = -v_peak * c_s / c_f * 1j * w * tau / (1 + 1j * w * tau)  # phasor, v = Im(X·e^(jωt))
    return np.imag(x * np.exp(1j * w * ts)) - np.imag(x) * np.exp(-ts / tau)


def finite_gain(v_peak, w, c_s, c_f, r_f, gain, ts):
    """v_out and v_n for v_out = −A·v_n; states (u, s, c) with V = V̂·s, s' = ω·c, c' = −ω·s."""
    c_eff = c_f + c_s / (1 + gain)
    a = np.array([[-1 / (r_f * c_eff), 0, -c_s * v_peak * w / c_eff], [0, 0, w], [0, -w, 0]])
    u = np.array([(linalg.expm(a * t) @ np.array([0.0, 0.0, 1.0]))[0] for t in ts])
    v_n = -u / (1 + gain)
    return -gain * v_n, v_n


def compute(inp: dict) -> dict:
    el = {e["name"]: e for e in inp["circuit"]["elements"]}
    v_peak, f = el["V"]["waveform"]["amplitude"], el["V"]["waveform"]["f"]
    c_s, c_f, r_f = el["Cs"]["c"], el["Cf"]["c"], el["Rf"]["r"]
    w = 2 * np.pi * f
    ts = np.array(inp["sample_times"], float)
    v_out = closed_form(v_peak, w, c_s, c_f, r_f, ts)
    scale = v_peak * c_s / c_f
    # Finite gain: relative error of the order (1 + C_s/C_f)/A.
    for gain, tol in ((1e6, 1e-5), (1e10, 1e-9)):
        v_a, v_n = finite_gain(v_peak, w, c_s, c_f, r_f, gain, ts)
        assert np.max(np.abs(v_a - v_out)) < tol * scale, (gain, np.max(np.abs(v_a - v_out)))
        assert np.max(np.abs(v_n)) <= scale / gain * 1.001
    # Input current: all of C_s·dV/dt (n stays at 0 V); it leaves through the feedback
    # network into the amplifier output. Currents n_plus → n_minus through the element.
    i_cs = c_s * v_peak * w * np.cos(w * ts)
    return {"samples": {"v_out": list(v_out), "v_n": [0.0] * len(ts), "i_out": list(i_cs), "i_in": list(-i_cs)}}


if __name__ == "__main__":
    oracle_util.run(__file__, compute, rel_tol=1e-10, abs_tol=1e-15)
