#!/usr/bin/env python3
"""Oracle for losses/steinmetz-ige-sine: iGSE of a sinusoidal B(t) equals the Steinmetz equation.

Route: quadrature over one period of the iGSE integrand k_i·|dB/dt|^α·ΔB^(β−α) for
B(t) = B̂·sin(2πft), with k_i from a quadrature of |cos θ|^α (checked against the Gamma-function
form), instead of the closed form k·f^α·B̂^β that case.json stores (asserted as a self-check).

Usage: python3 tests/reference/losses/steinmetz-ige-sine/oracle.py  (exit 0 = case.json agrees)
"""

import math
import sys
from pathlib import Path

_ref = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(_ref / "losses"), str(_ref)]
import magnetics_oracle as mo  # noqa: E402
import oracle_util  # noqa: E402


def compute(inp: dict) -> dict:
    core = inp["core"]
    sp = core["steinmetz"]
    k, a, b = sp["k"], sp["alpha"], sp["beta"]
    fl = core["flux"]
    assert fl["kind"] == "sine"
    f, b_pk = fl["f"], fl["b_peak"]
    w = 2 * math.pi * f
    p_v = mo.igse_waveform_quad(
        k, a, b,
        lambda t: b_pk * math.sin(w * t),
        lambda t: b_pk * w * math.cos(w * t),
        1.0 / f,
        breaks=[0.25 / f, 0.75 / f],  # zeros of dB/dt (kinks of |dB/dt|^α)
    )
    # Self-check: Steinmetz identity (Venkatachalam 2002: k_i is defined so that this holds).
    assert abs(p_v / mo.steinmetz(k, a, b, f, b_pk) - 1) < 1e-11
    return {"core": {"k_i": mo.k_i(k, a, b), "p_v_w_per_m3": p_v, "p_core_w": p_v * core["v_e"]}}


if __name__ == "__main__":
    # Quadrature at epsrel 1e-13 vs. closed-form case values: 1e-9 is rounding slack.
    oracle_util.run(__file__, compute, rel_tol=1e-9)
