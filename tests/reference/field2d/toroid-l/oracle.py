#!/usr/bin/env python3
"""Oracle for field2d/toroid-l: magnetic energy of H(r) = N·I_enc(r)/(2πr) by quadrature over core and winding layers.

Usage: python3 tests/reference/field2d/toroid-l/oracle.py  (exit 0 = case.json agrees)
"""

import math
import sys
from pathlib import Path

_ref = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(_ref / "field2d"), str(_ref)]
import field2d_oracle as fo  # noqa: E402
import oracle_util  # noqa: E402


def compute(inp: dict) -> dict:
    g, mur = inp["geometry"], inp["materials"]["mu_r_core"]
    r1, r2, tw, n, hgt = g["r_core_inner"], g["r_core_outer"], g["winding_thickness"], g["turns"], g["height"]
    ri, ro = r1 - tw, r2 + tw

    def h(r):  # A/m for I = 1 A per turn, N turns
        if r < r1:
            return n * (r * r - ri * ri) / (r1 * r1 - ri * ri) / (2 * math.pi * r)
        if r < r2:
            return n / (2 * math.pi * r)
        return n * (ro * ro - r * r) / (ro * ro - r2 * r2) / (2 * math.pi * r)

    def mu(r):
        return fo.MU0 * (mur if r1 <= r <= r2 else 1.0)

    l = hgt * fo.energy_l_per_m(h, mu, [ri, r1, r2, ro])
    l_core = fo.MU0 * mur * n * n * hgt / (2 * math.pi) * math.log(r2 / r1)
    assert 0 < l / l_core - 1 < 1e-3  # winding layers add a small positive part
    return {"results": [{"l_h": l}]}


if __name__ == "__main__":
    oracle_util.run(__file__, compute, rel_tol=1e-9)
