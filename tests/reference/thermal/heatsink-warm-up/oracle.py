#!/usr/bin/env python3
"""Oracle for thermal/heatsink-warm-up: two heat capacities with one heat source and no semiconductor, solved
with the eigenvalues of the 2x2 system by hand (no matrix library).

Usage: python3 tests/reference/thermal/heatsink-warm-up/oracle.py  (exit 0 = case.json agrees)
"""

import json
import math
import sys
from pathlib import Path

_ref = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(_ref)]
import oracle_util  # noqa: E402

# Points of the series that the case compares.
POINTS = {178: 90.0, 1078: 900.0}


def compute(inp: dict) -> dict:
    example = _ref.parents[1] / "examples" / "projects" / "heatsink-warm-up.jouleon"
    assert inp["project"] == json.loads(example.read_text()), "the case embeds the example unchanged"
    parts = {s["name"]: s.get("params") for s in inp["project"]["study"]["schematic"]["symbols"]}
    p = parts["P1"]["p"]
    c1, c2 = parts["Cth1"]["c_th"], parts["Cth2"]["c_th"]
    r1, r2 = parts["Rth1"]["r_th"], parts["Rth2"]["r_th"]
    t_a = inp["project"]["thermal"]["t_ambient"]
    # Steady state: the whole heat flows through both resistances.
    end = (t_a + p * (r1 + r2), t_a + p * r2)
    # x' = A x for the distance x from the steady state, with x(0) = T_a - end.
    a11, a12 = -1 / (r1 * c1), 1 / (r1 * c1)
    a21, a22 = 1 / (r1 * c2), -(1 / r1 + 1 / r2) / c2
    half, det = (a11 + a22) / 2, a11 * a22 - a12 * a21
    fast = half - math.sqrt(half**2 - det)
    slow = det / fast
    x0 = (t_a - end[0], t_a - end[1])

    def at(t: float) -> tuple[float, float]:
        # Eigenvector (a12, l - a11) of the eigenvalue l.
        v = [(a12, lam - a11) for lam in (fast, slow)]
        d = v[0][0] * v[1][1] - v[1][0] * v[0][1]
        k0 = (x0[0] * v[1][1] - v[1][0] * x0[1]) / d
        k1 = (v[0][0] * x0[1] - x0[0] * v[0][1]) / d
        e0, e1 = k0 * math.exp(fast * t), k1 * math.exp(slow * t)
        return tuple(end[i] + e0 * v[0][i] + e1 * v[1][i] for i in range(2))

    n = max(POINTS) + 1
    series = {"t_s": [None] * n, "plate": [None] * n, "sink": [None] * n}
    for k, t in POINTS.items():
        series["t_s"][k] = t
        series["plate"][k], series["sink"][k] = at(t)
    return {
        "thermal_nodes": [{"t_c": end[0]}, {"t_c": end[1]}],
        "series": {
            "t_s": series["t_s"],
            "signals": {f"T({s})": {"values": series[s]} for s in ("plate", "sink")},
        },
    }


if __name__ == "__main__":
    oracle_util.run(__file__, compute)
