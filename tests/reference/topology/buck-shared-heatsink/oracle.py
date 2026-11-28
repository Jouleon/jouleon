#!/usr/bin/env python3
"""Oracle for topology/buck-shared-heatsink: buck with both switches on one heat sink.

Route: losses from the first-principles buck model of ../buck_oracle.py (quadrature of the
inductor current waveform), temperatures from a nodal solve of the thermal network with
5 unknowns (2 junctions, 2 cases, sink; ambient is the reference) with numpy, instead of the
series/parallel closed form that case.json stores.

Usage: python3 tests/reference/topology/buck-shared-heatsink/oracle.py  (exit 0 = case.json agrees)
"""

import sys
from pathlib import Path

import numpy as np

_ref = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(_ref / "topology"), str(_ref)]
import buck_oracle  # noqa: E402
import oracle_util  # noqa: E402


def compute(inp: dict) -> dict:
    dev = inp["device"]
    buck_oracle.PARTS[dev["id"]] = dict(
        r_25=dev["r_ds_on_25"], alpha=dev["r_ds_on_tc"], e_on=dev["e_on_ref"],
        e_off=dev["e_off_ref"], i_ref=dev["i_ref"], v_ref=dev["v_ref"], r_th_jc=0.0)
    assert dev["r_ds_on_tc"] == 0.0  # losses independent of T_j: any thermal path gives them
    per = buck_oracle.compute({**inp, "high_side": dev["id"], "low_side": dev["id"],
                               "r_th_case_ambient": 1.0})
    sides = ["high_side", "low_side"]
    power = [per[s]["conduction_w"] + per[s]["switching_w"] for s in sides]
    paths = [inp["high_side_thermal"], inp["low_side_thermal"]]
    n = 2
    g = np.zeros((2 * n + 1, 2 * n + 1))

    def conductance(a, b, r):
        g[a, a] += 1 / r
        if b is not None:
            g[b, b] += 1 / r
            g[a, b] -= 1 / r
            g[b, a] -= 1 / r

    for k, p in enumerate(paths):
        conductance(k, n + k, p["r_th_jc"])
        conductance(n + k, 2 * n, p["r_th_case_sink"])
    conductance(2 * n, None, inp["r_th_sink_ambient"])
    q = np.zeros(2 * n + 1)
    q[:n] = power
    t = inp["t_ambient"] + np.linalg.solve(g, q)
    p_out = inp["v_out"] * inp["i_out"]
    out = {
        "total_w": sum(power),
        "t_sink_c": t[2 * n],
        "p_out_w": p_out,
        "efficiency": p_out / (p_out + sum(power)),
    }
    for k, s in enumerate(sides):
        out[s] = {"conduction_w": per[s]["conduction_w"], "switching_w": per[s]["switching_w"],
                  "t_j_c": t[k], "t_case_c": t[n + k]}
    return out


if __name__ == "__main__":
    # Quadrature to 1e-13 and a dense LU solve vs. closed-form case values: rounding slack only.
    oracle_util.run(__file__, compute, rel_tol=1e-9, abs_tol=1e-12)
