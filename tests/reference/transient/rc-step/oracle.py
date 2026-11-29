#!/usr/bin/env python3
"""Oracle for transient/rc-step: RC charging from a DC source switched on at t = 0.

Route: solve_ivp (Radau, rtol 1e-12) of C·dv/dt = (V − v)/R; closed form as self-check; an own
fixed-step trapezoidal run at the case's dt_max shows the time-step error stays below the case
tolerance (README, "Tolerances").

Usage: python3 tests/reference/transient/rc-step/oracle.py  (exit 0 = case.json agrees)
"""

import sys
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).resolve().parents[2])]
import numpy as np  # noqa: E402
import oracle_util  # noqa: E402
import transient_oracle as to  # noqa: E402


def compute(inp: dict) -> dict:
    el = {e["name"]: e for e in inp["circuit"]["elements"]}
    v, r, c = el["V1"]["v"], el["R1"]["r"], el["C1"]["c"]
    v0 = el["C1"].get("v0", 0.0)
    ts = np.array(inp["sample_times"], float)
    a, b = np.array([[-1.0 / (r * c)]]), np.array([v / (r * c)])
    v_c = to.ivp_linear(a, b, [v0], ts).y[0]
    closed = v + (v0 - v) * np.exp(-ts / (r * c))
    assert np.allclose(v_c, closed, rtol=1e-10, atol=1e-11)
    i_r = (v - v_c) / r
    # Time-step error of the trapezoidal rule at dt_max (case tolerance budget, README).
    dt = inp["dt_max"]
    n = round(ts[-1] / dt)
    trap = to.trapezoidal(a, b, np.array([v0]), dt, n)[:, 0]
    idx = np.round(ts / dt).astype(int)
    rel = np.abs(trap[idx][1:] - closed[1:]) / np.abs(closed[1:])
    print(f"trapezoidal at dt = {dt:g} s: max rel. error of v_c {rel.max():.2e}")
    assert rel.max() < 1e-5
    return {"samples": {"v_c": list(v_c), "i_r": list(i_r)}}


if __name__ == "__main__":
    # solve_ivp vs. closed form agree to ~1e-12; 1e-9 relative is rounding slack.
    oracle_util.run(__file__, compute, rel_tol=1e-9, abs_tol=1e-11)
