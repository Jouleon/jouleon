#!/usr/bin/env python3
"""Oracle for transient/capacitive-divider-sine: sine source on a capacitive divider (issue #303).

Expected values: the closed form of node b, (C1 + C2)·dv/dt + v/R = C1·dV/dt with v(0) = 0
(phasor solution plus the decaying start transient), and the source current −C1·d(V − v)/dt.

Self-checks, both without the closed form:
1. the same node equation as a linear system with the source as an oscillator state, solved
   exactly with the matrix exponential;
2. the full circuit with both capacitor voltages as states and a small resistance r_s in
   series with the source, which removes the loop (exact solution of the linear system from
   its phasor and eigenmodes): the values converge to the closed form with r_s → 0
   (error ∝ r_s).

Usage: python3 tests/reference/transient/capacitive-divider-sine/oracle.py  (exit 0 = case.json agrees)
"""

import sys
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).resolve().parents[2])]
import numpy as np  # noqa: E402
import oracle_util  # noqa: E402
from scipy import linalg  # noqa: E402


def closed_form(v_peak, w, c1, c2, r, ts):
    """v_b and the source current (a → ground through the source) at the times ts."""
    tau, k = r * (c1 + c2), c1 / (c1 + c2)
    x = v_peak * k * 1j * w * tau / (1 + 1j * w * tau)  # phasor of v_b, v = Im(X·e^(jωt))
    v_b = np.imag(x * np.exp(1j * w * ts)) - np.imag(x) * np.exp(-ts / tau)
    dv = v_peak * w * np.cos(w * ts)
    dv_b = np.imag(1j * w * x * np.exp(1j * w * ts)) + np.imag(x) / tau * np.exp(-ts / tau)
    return v_b, -c1 * (dv - dv_b)


def by_matrix_exponential(v_peak, w, c1, c2, r, ts):
    """States (v_b, s, c) with V = V̂·s, s' = ω·c, c' = −ω·s: v_b' = (C1·V̂·ω·c − v_b/R)/(C1 + C2)."""
    a = np.array([[-1 / (r * (c1 + c2)), 0, c1 * v_peak * w / (c1 + c2)], [0, 0, w], [0, -w, 0]])
    x0 = np.array([0.0, 0.0, 1.0])
    return np.array([(linalg.expm(a * t) @ x0)[0] for t in ts])


def with_series_resistance(v_peak, w, c1, c2, r, r_s, ts):
    """States x = (v1, v2): loop current i = (V − v1 − v2)/r_s, C1·v1' = i, C2·v2' = i − v2/R,
    so x' = A·x + B·V. Exact solution for V = V̂·sin(ωt) from x(0) = 0: the phasor
    X = (jω·I − A)⁻¹·B·V̂ plus the natural modes of A (eigenvalues about −1/(r_s·C) and −1/τ)
    that cancel it at t = 0. Returns v_b = v2 and the source current −i = −C1·v1'."""
    a = np.array([
        [-1 / (r_s * c1), -1 / (r_s * c1)],
        [-1 / (r_s * c2), -1 / (r_s * c2) - 1 / (r * c2)],
    ])
    b = np.array([1 / (r_s * c1), 1 / (r_s * c2)])
    x = np.linalg.solve(1j * w * np.eye(2) - a, b * v_peak)
    lam, vec = np.linalg.eig(a)
    k = np.linalg.solve(vec, -np.imag(x))  # modes that cancel the phasor at t = 0
    steady = np.imag(x[:, None] * np.exp(1j * w * ts))
    modes = vec @ (k[:, None] * np.exp(lam[:, None] * ts))
    d_steady = np.imag(1j * w * x[:, None] * np.exp(1j * w * ts))
    d_modes = vec @ ((k * lam)[:, None] * np.exp(lam[:, None] * ts))
    return (steady + modes)[1], -c1 * (d_steady + d_modes)[0]


def compute(inp: dict) -> dict:
    el = {e["name"]: e for e in inp["circuit"]["elements"]}
    v_peak, f = el["V"]["waveform"]["amplitude"], el["V"]["waveform"]["f"]
    c1, c2, r = el["C1"]["c"], el["C2"]["c"], el["R"]["r"]
    w = 2 * np.pi * f
    ts = np.array(inp["sample_times"], float)
    v_b, i_v = closed_form(v_peak, w, c1, c2, r, ts)
    amplitude = v_peak * w * r * c1 / np.sqrt(1 + (w * r * (c1 + c2)) ** 2)
    assert abs(amplitude - 86.45) < 0.005  # the value named in the issue
    assert np.allclose(by_matrix_exponential(v_peak, w, c1, c2, r, ts), v_b, rtol=1e-11, atol=1e-11)
    # Series resistance: error ∝ r_s, of the order ω·r_s·C1·C2/(C1 + C2) = 1.6e-7 per mΩ
    # (relative): 2.8e-6 at 10 mΩ and 3.0e-8 at 0.1 mΩ of the amplitude for v_b.
    errs = []
    for r_s, tol in ((1e-2, 1e-5), (1e-4, 1e-7)):
        v_s, i_s = with_series_resistance(v_peak, w, c1, c2, r, r_s, ts)
        e_v = np.max(np.abs(v_s - v_b)) / amplitude
        e_i = np.max(np.abs(i_s - i_v)) / (c1 * w * v_peak)
        assert e_v < tol and e_i < tol, (r_s, e_v, e_i)
        errs.append(e_v)
    assert 50 < errs[0] / errs[1] < 200, errs  # first order in r_s
    return {"samples": {"v_b": list(v_b), "i_v": list(i_v)}}


if __name__ == "__main__":
    oracle_util.run(__file__, compute, rel_tol=1e-10, abs_tol=1e-12)
