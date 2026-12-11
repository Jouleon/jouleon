#!/usr/bin/env python3
"""Oracle for transient/opamp-single-pole-step: non-inverting amplifier with a single-pole
amplifier (A_OL, GBW, output resistance), step response.

Route: the open loop A(s) = A_OL/(1 + s·A_OL/(2π·GBW)) as the state equation of the internal
amplifier voltage e, and the feedback network (output resistance, R2, R1) as a nodal system
solved numerically for the nodes `out` and `n` (no divider formulas inserted); solve_ivp
(Radau, rtol 1e-12). Self-check: the closed form G·V·(1 − e^(−t/τ)) with the divider factors
k and β. An own fixed-step trapezoidal run at dt_max gives the tolerance budget.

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
    # with ω_u = 2π·GBW.
    w_u = 2 * math.pi * gbw
    assert r_out > 0, "the nodal route of this oracle needs r_out > 0"
    # Feedback network for e = 1 V, nodal equations (KCL) of the nodes out and n:
    #   out: (v_out − e)/r_out + (v_out − v_n)/R2 = 0
    #   n:   (v_n − v_out)/R2 + v_n/R1 = 0   (no current into the amplifier input)
    g = np.array([[1 / r_out + 1 / r2, -1 / r2], [-1 / r2, 1 / r2 + 1 / r1]])
    c_out, c_n = np.linalg.solve(g, np.array([1 / r_out, 0.0]))
    a = np.array([[-(w_u / a_ol) * (1 + c_n * a_ol)]])
    b = np.array([w_u * v])
    e = to.ivp_linear(a, b, [0.0], ts).y[0]
    v_out = c_out * e
    # Current of the buffer (n_plus → n_minus through the element): minus the current it
    # delivers through r_out.
    i_buf = -(e - v_out) / r_out
    # Self-check with the divider factors.
    k = (r1 + r2) / (r1 + r2 + r_out)
    beta = r1 / (r1 + r2)
    gain = k * a_ol / (1 + beta * k * a_ol)
    tau = 1 / (w_u * (beta * k + 1 / a_ol))
    closed = gain * v * (1 - np.exp(-ts / tau))
    assert np.allclose(v_out, closed, rtol=1e-10, atol=1e-13)
    assert np.allclose(i_buf, -closed / (r1 + r2), rtol=1e-9, atol=1e-16)
    # Time-step error of the trapezoidal rule at dt_max (tolerance budget, README).
    dt = inp["dt_max"]
    n = round(ts[-1] / dt)
    trap = c_out * to.trapezoidal(a, b, np.array([0.0]), dt, n)[:, 0]
    grid = np.arange(n + 1) * dt
    exact = gain * v * (1 - np.exp(-grid / tau))
    rel = np.abs(trap[1:] - exact[1:]) / np.abs(exact[1:])
    print(f"tau = {tau:.6e} s, gain = {gain:.9f}; trapezoidal at dt = {dt:g} s: max rel. error {rel.max():.2e}, "
          f"at the last sample {rel[-1]:.2e}; finite-gain error 1 - G/(1/beta) = {1 - gain * beta:.4e}")
    assert rel.max() < 2e-5
    # The settled sample tests the final value (finite loop gain), not the time step.
    assert rel[-1] < 1e-8
    return {"samples": {"v_out": list(v_out), "i_out": list(i_buf)}}


if __name__ == "__main__":
    oracle_util.run(__file__, compute, rel_tol=1e-9, abs_tol=1e-13)
