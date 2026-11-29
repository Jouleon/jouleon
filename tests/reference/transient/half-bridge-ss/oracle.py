#!/usr/bin/env python3
"""Oracle for transient/half-bridge-ss: DC-DC half bridge, R-L load from the switch node to the
DC-link midpoint, periodic steady state of the switch currents.

Route: exact PSS of the one-state PWL circuit (L·di/dt = ±V_dc/2 − R·i; matrix exponential,
(I − Φ)·x0 = φ, quad integrals), compared with the triangle (mode-1) closed forms of the case using
the case tolerance; the curvature estimate of the README is asserted.

Usage: python3 tests/reference/transient/half-bridge-ss/oracle.py  (exit 0 = case.json agrees)
"""

import math
import sys
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).resolve().parents[2])]
import numpy as np  # noqa: E402
import transient_oracle as to  # noqa: E402


def compute(inp: dict) -> dict:
    assert inp["template"] == "half_bridge" and inp["load"]["to"] == "midpoint"
    v_dc, d, f = inp["v_dc"], inp["duty"], inp["f_sw"]
    r, l_ = inp["load"]["r"], inp["load"]["l"]
    assert to.switch_r_on(inp["high_side"]) == 0.0 and to.switch_r_on(inp["low_side"]) == 0.0
    a = np.array([[-r / l_]])
    segs = [to.Segment(a, np.array([v_dc / 2 / l_]), d / f),
            to.Segment(a, np.array([-v_dc / 2 / l_]), (1 - d) / f)]
    x0 = to.pss_start(segs)
    to.check_periodic_by_ivp(segs, x0)
    t = 1.0 / f

    def avg(fn, which=None):
        return to.period_integral(segs, x0, fn, which) / t

    i = lambda k, x: x[0]  # noqa: E731
    i2 = lambda k, x: x[0] ** 2  # noqa: E731
    lo, hi = to.extrema(segs, x0, i)
    out = {"i_l": {"avg": avg(i), "rms": math.sqrt(avg(i2)), "min": lo, "max": hi, "pp": hi - lo},
           "i_hs": {"avg": avg(i, {0}), "rms": math.sqrt(avg(i2, {0}))},
           "i_ls": {"avg": avg(i, {1}), "rms": math.sqrt(avg(i2, {1}))}}
    # README estimate: segment curvature shifts a segment mean by ≈ ΔI·h/(12·τ).
    i_dc, d_i, tau = (2 * d - 1) * v_dc / (2 * r), v_dc * d * (1 - d) / (l_ * f), l_ / r
    est = d_i * max(d, 1 - d) * t / (12 * tau) / i_dc
    dev = abs(out["i_hs"]["avg"] / (d * i_dc) - 1)
    print(f"curvature estimate {est:.2e}, exact deviation of avg i_hs {dev:.2e}")
    assert dev <= 1.5 * est
    return {"signals": {k: to.stats(v) for k, v in out.items()}}


if __name__ == "__main__":
    to.run_with_case_tolerances(__file__, compute)
