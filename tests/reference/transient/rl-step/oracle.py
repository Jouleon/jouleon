#!/usr/bin/env python3
"""Oracle for transient/rl-step: RL current build-up from a DC source switched on at t = 0.

Route: solve_ivp (Radau, rtol 1e-12) of L·di/dt = V − R·i; closed form as self-check; an own
fixed-step trapezoidal run at the case's dt_max for the time-step error estimate.

Usage: python3 tests/reference/transient/rl-step/oracle.py  (exit 0 = case.json agrees)
"""

import sys
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).resolve().parents[2])]
import numpy as np  # noqa: E402
import oracle_util  # noqa: E402
import transient_oracle as to  # noqa: E402


def compute(inp: dict) -> dict:
    el = {e["name"]: e for e in inp["circuit"]["elements"]}
    v, r, l_ = el["V1"]["v"], el["R1"]["r"], el["L1"]["l"]
    i0 = el["L1"].get("i0", 0.0)
    ts = np.array(inp["sample_times"], float)
    a, b = np.array([[-r / l_]]), np.array([v / l_])
    i_l = to.ivp_linear(a, b, [i0], ts).y[0]
    closed = v / r + (i0 - v / r) * np.exp(-ts * r / l_)
    assert np.allclose(i_l, closed, rtol=1e-10, atol=1e-11)
    v_l = v - r * i_l
    dt = inp["dt_max"]
    trap = to.trapezoidal(a, b, np.array([i0]), dt, round(ts[-1] / dt))[:, 0]
    idx = np.round(ts / dt).astype(int)
    rel = np.abs(trap[idx][1:] - closed[1:]) / np.abs(closed[1:])
    rel_v = np.abs((v - r * trap[idx][1:]) - v_l[1:]) / np.abs(v_l[1:])
    print(f"trapezoidal at dt = {dt:g} s: max rel. error i_l {rel.max():.2e}, "
          f"v_l (t <= 2 tau) {rel_v[ts[1:] <= 2 * l_ / r].max():.2e}")
    assert rel.max() < 1e-5
    return {"samples": {"i_l": list(i_l), "v_l": list(v_l)}}


if __name__ == "__main__":
    oracle_util.run(__file__, compute, rel_tol=1e-9, abs_tol=1e-11)
