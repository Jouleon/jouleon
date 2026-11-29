#!/usr/bin/env python3
"""Oracle for topology/b6-shared-heatsink: B6 losses on one shared heat sink.

Route: device losses by numerical integration over one output period (the oracle of
topology/b6-spwm-igbt, scipy.integrate.quad), temperatures from a full nodal solve of the
thermal network with 25 unknowns (12 junctions, 12 cases, sink; ambient is the reference) with numpy,
instead of the series/parallel closed form that case.json stores.

Usage: python3 tests/reference/topology/b6-shared-heatsink/oracle.py  (exit 0 = case.json agrees)
"""

import importlib.util
import sys
from pathlib import Path

import numpy as np

_here = Path(__file__).resolve().parent
sys.path.insert(0, str(_here.parents[1]))
import oracle_util  # noqa: E402

_spec = importlib.util.spec_from_file_location("b6_oracle", _here.parent / "b6-spwm-igbt" / "oracle.py")
b6_oracle = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(b6_oracle)


def compute(inp: dict) -> dict:
    per = b6_oracle.compute(inp)  # temperature-independent device: losses do not depend on T_j
    p_igbt = per["igbt"]["conduction_w"] + per["igbt"]["switching_w"]
    p_diode = per["diode"]["conduction_w"] + per["diode"]["reverse_recovery_w"]
    n = 12
    power = [p_igbt] * 6 + [p_diode] * 6
    paths = [inp["igbt_thermal"]] * 6 + [inp["diode_thermal"]] * 6
    # Unknowns: T_j[0..12], T_case[12..24], T_sink[24]; temperature rises above ambient.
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
    rise = np.linalg.solve(g, q)
    t = inp["t_ambient"] + rise
    devices = []
    for k in range(n):
        # IGBTs: switching_w (turn-on + turn-off), reverse_recovery_w = 0; diodes: recovery loss.
        src = {**per["igbt"], "reverse_recovery_w": 0.0} if k < 6 else per["diode"]
        devices.append({**src, "t_j_c": t[k], "t_case_c": t[n + k]})
    return {
        "total_w": sum(power),
        "t_sink_c": t[2 * n],
        "devices": devices,
        "t_j_max_igbt_c": max(t[:6]),
        "t_j_max_diode_c": max(t[6:n]),
    }


if __name__ == "__main__":
    # Quadrature to 1e-13 and a dense LU solve vs. closed-form case values: rounding slack only.
    oracle_util.run(__file__, compute, rel_tol=1e-9, abs_tol=1e-9)
