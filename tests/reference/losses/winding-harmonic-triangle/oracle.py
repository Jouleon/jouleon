#!/usr/bin/env python3
"""Oracle for losses/winding-harmonic-triangle: harmonic copper loss of a buck triangle current
with R_ac ∝ √f above a corner frequency.

Route: harmonic RMS values from Fourier quadrature of the waveform (n ≤ 32, checked against the
closed form ΔI·|sin πnD|/(π²n²D(1−D)·√2)), then a direct sum Σ I_n²·R_dc·F_R(n·f) to
n = 2·10⁶, instead of the Hurwitz-zeta closed form of the infinite series that case.json stores
(asserted as a self-check). Also checks the remainder bound behind the case tolerance.

Usage: python3 tests/reference/losses/winding-harmonic-triangle/oracle.py  (exit 0 = agrees)
"""

import math
import sys
from pathlib import Path

import numpy as np

_ref = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(_ref / "losses"), str(_ref)]
import magnetics_oracle as mo  # noqa: E402
import oracle_util  # noqa: E402

F_CORNER = 1.5e5  # Hz, the corner of the case's F_R model (README); the table must match it


def f_r_model(f):
    return np.maximum(1.0, np.sqrt(f / F_CORNER))


def compute(inp: dict) -> dict:
    w = inp["winding"]
    assert w["t_winding"] == 20  # R = R20
    r_dc = w["r_dc_20"]
    cur = w["current"]
    assert cur["kind"] == "triangle"
    i_dc, d_i, duty, f, n_h = cur["i_dc"], cur["delta_i"], cur["duty"], cur["f"], cur["harmonics"]
    tab = w["f_r"]
    assert tab["kind"] == "table"
    # The table samples the model exactly at the harmonic frequencies 1..N.
    assert np.allclose(tab["f"], f * np.arange(1, n_h + 1), rtol=1e-15)
    assert np.allclose(tab["factor"], f_r_model(np.array(tab["f"])), rtol=1e-15)

    harmonics = []
    for n in range(1, n_h + 1):
        i_q = mo.triangle_harmonic_rms_quad(n, i_dc, d_i, duty)
        assert abs(i_q - mo.triangle_harmonic_rms(n, d_i, duty)) < 1e-12 * d_i
        harmonics.append({"n": n, "f_hz": n * f, "i_rms_a": i_q, "f_r": float(f_r_model(n * f))})

    n = np.arange(1, 2_000_001, dtype=float)
    i2 = (d_i * np.abs(np.sin(np.pi * n * duty)) / (np.pi**2 * n**2 * duty * (1 - duty))) ** 2 / 2
    p_ac = float(np.sum(i2[::-1] * r_dc * f_r_model(n * f)[::-1]))  # small terms first
    i_rms = math.sqrt(i_dc**2 + float(np.sum(i2[::-1])))

    # Self-check: closed forms of the infinite series (README).
    c = d_i**2 / (2 * math.pi**4 * duty**2 * (1 - duty) ** 2)  # I_n² = c·sin²(πnD)/n⁴
    assert abs(c * mo.sin2_dirichlet(4, duty) - d_i**2 / 12) < 1e-13  # Parseval
    s1 = math.sin(math.pi * duty) ** 2
    g = math.sqrt(f / F_CORNER)
    assert f < F_CORNER < 2 * f  # n = 1 below the corner, n ≥ 2 above
    series = s1 + g * (mo.sin2_dirichlet(3.5, duty) - s1)
    assert abs(p_ac / (r_dc * c * series) - 1) < 1e-10, (p_ac, r_dc * c * series)
    assert abs(i_rms - math.sqrt(i_dc**2 + d_i**2 / 12)) < 1e-12

    # Remainder bound used for the case tolerance: Σ_{n>N} ≤ R·c·g·∫_N^∞ x^(−3.5) dx.
    p_n = sum(h["i_rms_a"] ** 2 * r_dc * h["f_r"] for h in harmonics)
    bound = r_dc * c * g * n_h**-2.5 / 2.5
    assert 0 < p_ac - p_n <= bound, (p_ac - p_n, bound)
    i2_bound = c / (3 * n_h**3)
    assert 0 < (i_rms**2 - i_dc**2 - sum(h["i_rms_a"] ** 2 for h in harmonics)) <= i2_bound

    p_dc = i_dc**2 * r_dc
    return {
        "winding": {
            "r_dc_ohm": r_dc,
            "i_rms_a": i_rms,
            "p_dc_w": p_dc,
            "p_ac_w": p_ac,
            "p_winding_w": p_dc + p_ac,
            "harmonics": harmonics,
        }
    }


if __name__ == "__main__":
    # Direct sum to 2e6 (tail ~1e-17 W) and quadrature vs. closed-form values: rounding slack.
    oracle_util.run(__file__, compute, rel_tol=1e-9, abs_tol=1e-12)
