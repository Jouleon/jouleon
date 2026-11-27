#!/usr/bin/env python3
"""Oracle for field2d/dc-limit: f = 0 from the DC energy integral, f = 1 Hz from the tube diffusion ODE.

Usage: python3 tests/reference/field2d/dc-limit/oracle.py  (exit 0 = case.json agrees)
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
    ri, ro, rr = g["r_inner"], g["r_outer"], g["r_return"]
    l_ext = fo.MU0 / (2 * math.pi) * math.log(rr / ro)
    out = []
    for f in inp["frequencies"]:
        if f == 0.0:
            h = lambda r: (r * r - ri * ri) / (ro * ro - ri * ri) / (2 * math.pi * r)  # noqa: E731
            l_int = fo.energy_l_per_m(h, lambda r: fo.MU0, [ri, ro])
            r = 1 / (s * math.pi * (ro * ro - ri * ri))
        else:
            z = fo.tube_z_ode(ri, ro, s, f)
            r, l_int = z.real, z.imag / (2 * math.pi * f)
        assert abs(l_int / fo.tube_l_internal(ri, ro, False) - 1) < 1e-7
        out.append({"r_ohm_per_m": r, "l_h_per_m": l_int + l_ext})
    return {"results": out}


if __name__ == "__main__":
    # at 1 Hz (t/δ = 0.015) the AC correction is ~4e-9 relative; 1e-7 covers it
    oracle_util.run(__file__, compute, rel_tol=1e-7)
