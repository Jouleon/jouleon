#!/usr/bin/env python3
"""Oracle for field2d/coax-l: magnetic energy from Ampère's law H(r) by quadrature; R' from the loss integral.

Usage: python3 tests/reference/field2d/coax-l/oracle.py  (exit 0 = case.json agrees)
"""

import math
import sys
from pathlib import Path

_ref = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(_ref / "field2d"), str(_ref)]
import field2d_oracle as fo  # noqa: E402
import oracle_util  # noqa: E402


def compute(inp: dict) -> dict:
    g, s = inp["geometry"], inp["materials"]["sigma"]
    a, b, c = g["r_inner"], g["r_outer_inner"], g["r_outer_outer"]

    def h(r):  # A/m for I = 1 A: enclosed current / (2πr)
        if r < a:
            return r * r / (a * a) / (2 * math.pi * r)
        if r < b:
            return 1 / (2 * math.pi * r)
        return (c * c - r * r) / (c * c - b * b) / (2 * math.pi * r)

    l = fo.energy_l_per_m(h, lambda r: fo.MU0, [0.0, a, b, c])
    r_dc = 1 / (s * math.pi * a * a) + 1 / (s * math.pi * (c * c - b * b))  # uniform DC current
    l_cf = fo.MU0 / (2 * math.pi) * math.log(b / a) + fo.MU0 / (8 * math.pi) + fo.tube_l_internal(b, c, True)
    assert abs(l / l_cf - 1) < 1e-11
    return {"results": [{"l_h_per_m": l, "r_ohm_per_m": r_dc}]}


if __name__ == "__main__":
    oracle_util.run(__file__, compute, rel_tol=1e-9)
