#!/usr/bin/env python3
"""Oracle for mission/rc-step-trapezoidal (shared with mission/rc-step): single RC power step.

Route: the closed form θ(t) = P·R·(1 − e^{−t/τ}) at the recorded sample times (the tool's
sample k is t = k·h, h = period/⌈period/h_max⌉ for one segment), T_j = T_a + θ. Energy
∫P dt = P·t_end. No Jouleon.

Usage: python3 tests/reference/mission/rc-step-trapezoidal/oracle.py  (exit 0 = case.json agrees)
"""

import math
import sys
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).resolve().parents[2])]
import mission_oracle as mo  # noqa: E402
import oracle_util  # noqa: E402


def compute(inp: dict) -> dict:
    inp = mo.tool_input(inp)
    th = inp["thermal"]
    if th["type"] == "foster":
        (el,) = th["elements"]
        r, tau = el["r"], el["tau"]
    else:  # one Cauer stage: τ = R·C, identical to the Foster element
        (el,) = th["elements"]
        r, tau = el["r"], el["r"] * el["c"]
    prof, opt = inp["profile"], inp["options"]
    assert prof["interpolation"] == "step" and prof["repeat"] == 1 and len(prof["time"]) == 2
    p = prof["values"][0][0]
    t_end = prof["time"][1] - prof["time"][0]
    n = math.ceil(t_end / opt["h_max"])
    h = t_end / n
    t_a = opt["t_ambient"]
    t_j = [t_a + mo.rc_rise(0.0, r, tau, p, k * h) for k in range(n + 1)]
    return {"t_j": [t_j], "t_j_max": [max(t_j)], "t_j_min": [min(t_j)], "energy": [p * t_end],
            "steps": n}


if __name__ == "__main__":
    # Closed form in double precision: rounding only.
    oracle_util.run(__file__, compute, rel_tol=1e-12, abs_tol=1e-12)
