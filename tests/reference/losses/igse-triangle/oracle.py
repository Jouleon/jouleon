#!/usr/bin/env python3
"""Oracle for losses/igse-triangle: iGSE of a triangular (piecewise-linear) B(t), duty D.

Route: every segment of the B(t) points in case.json is resampled densely and the iGSE time
integral (1/T)∫|dB/dt|^α dt is summed from finite differences, with k_i from a quadrature,
instead of the closed form k_i·ΔB^β·f^α·(D^(1−α) + (1−D)^(1−α)) that case.json stores
(asserted as a self-check).

Usage: python3 tests/reference/losses/igse-triangle/oracle.py  (exit 0 = case.json agrees)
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
    assert fl["kind"] == "piecewise_linear"
    t, bb = fl["t"], fl["b"]
    assert bb[0] == bb[-1] and len(t) == 3  # closed period, one rise and one fall
    p_v = mo.igse_pwl_samples(k, a, b, t, bb)
    period = t[-1] - t[0]
    duty = (t[1] - t[0]) / period
    d_b = max(bb) - min(bb)
    closed = mo.igse_triangle_closed(k, a, b, 1 / period, d_b, duty)
    assert abs(p_v / closed - 1) < 1e-11, (p_v, closed)
    return {"core": {"k_i": mo.k_i(k, a, b), "p_v_w_per_m3": p_v, "p_core_w": p_v * core["v_e"]}}


if __name__ == "__main__":
    # Finite differences are exact on linear segments; 1e-9 is rounding slack.
    oracle_util.run(__file__, compute, rel_tol=1e-9)
