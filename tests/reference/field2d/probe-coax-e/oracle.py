#!/usr/bin/env python3
"""Oracle for field2d/probe-coax-e: potential and E in a coaxial capacitor at points, from
Gauss's law, cross-checked by a quadrature of E over the gap and by the line charge.

Usage: python3 tests/reference/field2d/probe-coax-e/oracle.py  (exit 0 = case.json agrees)
"""

import math
import sys
from pathlib import Path

from scipy import integrate

_ref = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(_ref / "field2d"), str(_ref)]
import field2d_oracle as fo  # noqa: E402
import oracle_util  # noqa: E402


def compute(inp: dict) -> dict:
    a, b = inp["geometry"]["r_inner"], inp["geometry"]["r_outer"]
    eps_r = inp["materials"]["eps_r"]
    (v,) = inp["voltages"]
    # Gauss: E_r = q'/(2π·ε·r) with the line charge q' = C'·V.
    q = fo.coax_c(a, b, eps_r) * v

    def e_r(r: float) -> float:
        return q / (2 * math.pi * fo.EPS0 * eps_r * r)

    # The voltage is the line integral of E over the gap.
    u, _ = integrate.quad(e_r, a, b, epsabs=0, epsrel=1e-13)
    assert abs(u / v - 1) < 1e-12
    points = []
    for x, y in inp["points"]:
        r = math.hypot(x, y)
        phi, _ = integrate.quad(e_r, r, b, epsabs=0, epsrel=1e-13)  # outer conductor at 0 V
        assert abs(phi - v * math.log(b / r) / math.log(b / a)) < 1e-11 * abs(v)
        e = v / (r * math.log(b / a))
        assert abs(e_r(r) / e - 1) < 1e-12
        points.append({"phi_v": phi, "e_x_v_per_m": e * x / r, "e_y_v_per_m": e * y / r, "e_abs_v_per_m": e})
    return {"voltages_v": [v], "points": points}


if __name__ == "__main__":
    oracle_util.run(__file__, compute, rel_tol=1e-9, abs_tol=1e-9)
