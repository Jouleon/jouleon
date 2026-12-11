#!/usr/bin/env python3
"""Oracle for transient/capacitive-divider-pulse: pulse source on a capacitive divider (#303).

Expected values: at every pulse edge the same charge flows through C1 and C2, so v_b jumps by
±(V_high − V_low)·C1/(C1 + C2); between the edges C2 discharges through R while C1 follows,
v_b ∝ e^(−t/τ) with τ = R·(C1 + C2). The source current between the edges is C1·dv_b/dt.
A sample on an edge is the value after it.

Self-check without the jump rule: the full circuit with both capacitor voltages as states and a
resistance r_s in series with the source, which removes the loop and turns every jump into a
fast transient (time constant r_s·C1·C2/(C1 + C2)); exact piecewise solution from the
eigenmodes. Sampled a few of its time constants after an edge, it converges to the closed
form with r_s → 0.

Usage: python3 tests/reference/transient/capacitive-divider-pulse/oracle.py  (exit 0 = case.json agrees)
"""

import sys
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).resolve().parents[2])]
import numpy as np  # noqa: E402
import oracle_util  # noqa: E402


def edges(w: dict, t_stop: float) -> list[tuple[float, float]]:
    """(time, source value after it) of the pulse edges in [0, t_stop], rising first."""
    out, k = [], 0
    while w["delay"] + k * w["period"] <= t_stop:
        t0 = w["delay"] + k * w["period"]
        out += [(t0, w["v_high"]), (t0 + w["width"], w["v_low"])]
        k += 1
    return [e for e in out if e[0] <= t_stop]


def closed_form(w, c1, c2, r, ts):
    """v_b and the source current at the times ts (on an edge: after it)."""
    tau, k = r * (c1 + c2), c1 / (c1 + c2)
    v_b = np.zeros(len(ts))
    for n, t in enumerate(ts):
        v, t_prev, src = 0.0, 0.0, w["v_low"]
        for t_e, v_new in edges(w, t):
            v = v * np.exp(-(t_e - t_prev) / tau) + k * (v_new - src)
            t_prev, src = t_e, v_new
        v_b[n] = v * np.exp(-(t - t_prev) / tau)
    # Between edges dV/dt = 0: i(V) = −C1·d(V − v_b)/dt = C1·dv_b/dt = −C1·v_b/τ.
    return v_b, -c1 * v_b / tau


def with_series_resistance(w, c1, c2, r, r_s, ts):
    """States x = (v1, v2): C1·v1' = i, C2·v2' = i − v2/R with i = (V − v1 − v2)/r_s; per
    interval of constant V the exact solution x_p + e^(A·t)·(x0 − x_p). Returns v_b = v2 and
    the source current −i."""
    a = np.array([
        [-1 / (r_s * c1), -1 / (r_s * c1)],
        [-1 / (r_s * c2), -1 / (r_s * c2) - 1 / (r * c2)],
    ])
    b = np.array([1 / (r_s * c1), 1 / (r_s * c2)])
    lam, vec = np.linalg.eig(a)

    def advance(x0, src, dt):
        x_p = np.linalg.solve(a, -b * src)
        return x_p + np.real(vec @ (np.exp(lam * dt) * np.linalg.solve(vec, x0 - x_p)))

    v_b, i_v = np.zeros(len(ts)), np.zeros(len(ts))
    for n, t in enumerate(ts):
        x, t_prev, src = np.zeros(2), 0.0, w["v_low"]
        for t_e, v_new in edges(w, t):
            x = advance(x, src, t_e - t_prev)
            t_prev, src = t_e, v_new
        x = advance(x, src, t - t_prev)
        v_b[n], i_v[n] = x[1], -(src - x[0] - x[1]) / r_s
    return v_b, i_v


def compute(inp: dict) -> dict:
    el = {e["name"]: e for e in inp["circuit"]["elements"]}
    w, c1, c2, r = el["V"]["waveform"], el["C1"]["c"], el["C2"]["c"], el["R"]["r"]
    ts = np.array(inp["sample_times"], float)
    v_b, i_v = closed_form(w, c1, c2, r, ts)
    jump = (w["v_high"] - w["v_low"]) * c1 / (c1 + c2)
    tau = r * (c1 + c2)
    # Series resistance, both solutions sampled 40 fast time constants after the sample times
    # (past the fast transient of an edge, e^(−40) left): error ∝ r_s, of the order of the
    # fast time constant over τ (1.2e-6 of the jump at 10 mΩ, 1.2e-8 at 0.1 mΩ for v_b).
    errs = []
    for r_s, tol in ((1e-2, 1e-5), (1e-4, 1e-7)):
        shift = 40 * r_s * c1 * c2 / (c1 + c2)
        v_s, i_s = with_series_resistance(w, c1, c2, r, r_s, ts + shift)
        v_c, i_c = closed_form(w, c1, c2, r, ts + shift)
        e_v = np.max(np.abs(v_s - v_c)) / jump
        e_i = np.max(np.abs(i_s - i_c)) / (c1 * jump / tau)
        assert e_v < tol and e_i < tol, (r_s, e_v, e_i)
        errs.append(e_v)
    assert 50 < errs[0] / errs[1] < 200, errs  # first order in r_s
    return {"samples": {"v_b": list(v_b), "i_v": list(i_v)}}


if __name__ == "__main__":
    oracle_util.run(__file__, compute, rel_tol=1e-10, abs_tol=1e-12)
