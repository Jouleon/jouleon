#!/usr/bin/env python3
"""Oracle for field2d/f5-rl-step-stranded: closed-form coax inductance (energy integral of
Ampère's H(r), cross-checked with the three-term formula) and the RL step response.

Usage: python3 tests/reference/field2d/f5-rl-step-stranded/oracle.py  (exit 0 = case.json agrees)
"""

import math
import sys
from pathlib import Path

_ref = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(_ref / "field2d"), str(_ref)]
import field2d_oracle as fo  # noqa: E402
import oracle_util  # noqa: E402


def l_per_m(a: float, b: float, c: float) -> float:
    """L' (H/m) of the coax loop per turn² with uniform current density in both conductors."""

    def h(r):  # A/m for I = 1 A
        if r < a:
            return r * r / (a * a) / (2 * math.pi * r)
        if r < b:
            return 1 / (2 * math.pi * r)
        return (c * c - r * r) / (c * c - b * b) / (2 * math.pi * r)

    l_e = fo.energy_l_per_m(h, lambda r: fo.MU0, [0.0, a, b, c])
    l_cf = fo.MU0 / (8 * math.pi) + fo.MU0 / (2 * math.pi) * math.log(b / a) + fo.tube_l_internal(b, c, True)
    assert abs(l_e / l_cf - 1) < 1e-11
    return l_cf


def compute(inp: dict) -> dict:
    g = inp["geometry"]
    n, lz = g["turns"], inp["length_z"]
    l = n * n * lz * l_per_m(g["r_inner"], g["r_outer_inner"], g["r_outer_outer"])  # H
    r_tot = inp["r_dc"] + inp["r_series"]
    v = inp["v_step"]
    tau = l / r_tot
    i_inf = v / r_tot
    steps = math.ceil(inp["t_stop"] / inp["h"] - 1e-9)
    t_end = steps * inp["h"]
    i_end = i_inf * (1 - math.exp(-t_end / tau))
    # The tool reads τ as the 63.2 % crossing of the last current i_end (not of i_inf):
    tau_63 = -tau * math.log(1 - (1 - math.exp(-1)) * i_end / i_inf)
    di_end = i_inf / tau * math.exp(-t_end / tau)
    return {
        "samples": [{"i_a": i_inf * (1 - math.exp(-t / tau))} for t in inp["sample_times"]],
        "tau_63_s": tau_63,
        "i_final_a": i_end,
        "v_end_v": inp["r_dc"] * i_end + l * di_end,
        "w_end_j": 0.5 * l * i_end * i_end,
        "tau_s": tau,
        "l_h": l,
    }


if __name__ == "__main__":
    oracle_util.run(__file__, compute, rel_tol=1e-9)
