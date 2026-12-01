#!/usr/bin/env python3
"""Oracle for mission/energy-balance: two-stage Cauer ladder under a square load.

Route: exact interval solution of C·dθ/dt = −G·θ + P (matrix exponential, scipy.linalg.expm)
interval by interval; heat to ambient ∫θ_last/R_last dt by adaptive quadrature of the same
closed form. Asserts the balance ∫P dt = Σ C_i·θ_i(end) + ∫ heat to ambient to 1e-9 (the
case's physical statement) and returns the node temperatures. No Jouleon.

Usage: python3 tests/reference/mission/energy-balance/oracle.py  (exit 0 = case.json agrees)
"""

import math
import sys
from pathlib import Path

import numpy as np

sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).resolve().parents[2])]
import mission_oracle as mo  # noqa: E402
import oracle_util  # noqa: E402


def compute(inp: dict) -> dict:
    inp = mo.tool_input(inp)
    th, prof, opt = inp["thermal"], inp["profile"], inp["options"]
    assert th["type"] == "cauer" and th.get("scheme", "exponential") == "exponential"
    c, g, b = mo.cauer_matrices(th["elements"])
    t_a, h_max = opt["t_ambient"], opt["h_max"]
    times, rows = prof["time"], prof["values"]
    assert prof["interpolation"] == "step"
    theta = np.zeros(len(c))
    nodes = [[t_a] for _ in c]
    e_in = e_out = 0.0
    for _ in range(prof["repeat"]):
        for k in range(len(times) - 1):
            seg, p = times[k + 1] - times[k], rows[k][0]
            n = math.ceil(seg / h_max)
            for _ in range(n):
                pv = np.zeros(len(c))
                pv[0] = p
                e_out += mo.heat_to_ambient(theta, c, g, b, pv, seg / n)
                theta = mo.network_step(theta, c, g, pv, seg / n)
                e_in += p * seg / n
                for i in range(len(c)):
                    nodes[i].append(t_a + theta[i])
    stored = float(c @ theta)
    assert abs(e_in - stored - e_out) < 1e-9 * e_in, (e_in, stored, e_out)
    print(f"  balance: in {e_in:.12g} J = stored {stored:.12g} J + to ambient {e_out:.12g} J")
    return {"t_j": [nodes[0]], "node_temperatures": nodes, "energy": [e_in],
            "derived": {"stored_j": stored, "to_ambient_j": e_out}}


if __name__ == "__main__":
    # expm and quadrature at 1e-13: 1e-10 is slack.
    oracle_util.run(__file__, compute, rel_tol=1e-10, abs_tol=1e-12)
