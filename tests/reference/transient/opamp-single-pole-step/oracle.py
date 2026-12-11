#!/usr/bin/env python3
"""Oracle for transient/opamp-single-pole-step: non-inverting amplifier with a single-pole
amplifier (A_OL, GBW, output resistance), step response.

Route: transfer function of the open loop A(s) = A_OL/(1 + s·A_OL/(2π·GBW)) and of the
feedback network with the output resistance, closed to one first-order differential equation
of the output; solve_ivp (Radau, rtol 1e-12); closed form G·V·(1 − e^(−t/τ)) as self-check; an
own fixed-step trapezoidal run at dt_max for the tolerance budget.

Usage: python3 tests/reference/transient/opamp-single-pole-step/oracle.py  (exit 0 = case.json agrees)
"""

import math
import sys
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).resolve().parents[2])]
import numpy as np  # noqa: E402
import oracle_util  # noqa: E402
import transient_oracle as to  # noqa: E402


def compute(inp: dict) -> dict:
    el = {e["name"]: e for e in inp["circuit"]["elements"]}
    v = el["V1"]["v"]
    r1, r2 = el["R1"]["r"], el["R2"]["r"]
    u = el["U1"]
    a_ol, gbw, r_out = u["a_ol"], u["gbw"], u.get("r_out", 0.0)
    ts = np.array(inp["sample_times"], float)
    # Internal amplifier voltage e = A(s)·(v_in − v_n): (A_OL/ω_u)·de/dt = A_OL·(v_in − v_n) − e
    # with ω_u = 2π·GBW. The output resistance and the divider give v_out = k·e, v_n = β·v_out.
    w_u = 2 * math.pi * gbw
    k = (r1 + r2) / (r1 + r2 + r_out)
    beta = r1 / (r1 + r2)
    a = np.array([[-(w_u / a_ol) * (1 + beta * k * a_ol)]])
    b = np.array([w_u * v])
    e = to.ivp_linear(a, b, [0.0], ts).y[0]
    v_out = k * e
    gain = k * a_ol / (1 + beta * k * a_ol)
    tau = 1 / (w_u * (beta * k + 1 / a_ol))
    closed = gain * v * (1 - np.exp(-ts / tau))
    assert np.allclose(v_out, closed, rtol=1e-10, atol=1e-13)
    # Time-step error of the trapezoidal rule at dt_max (tolerance budget, README).
    dt = inp["dt_max"]
    n = round(ts[-1] / dt)
    trap = k * to.trapezoidal(a, b, np.array([0.0]), dt, n)[:, 0]
    grid = np.arange(n + 1) * dt
    exact = gain * v * (1 - np.exp(-grid / tau))
    rel = np.abs(trap[1:] - exact[1:]) / np.abs(exact[1:])
    print(f"tau = {tau:.6e} s, gain = {gain:.9f}; trapezoidal at dt = {dt:g} s: max rel. error {rel.max():.2e}")
    assert rel.max() < 2e-5
    return {"samples": {"v_out": list(v_out), "i_out": list(-v_out / (r1 + r2))}}


if __name__ == "__main__":
    oracle_util.run(__file__, compute, rel_tol=1e-9, abs_tol=1e-13)
