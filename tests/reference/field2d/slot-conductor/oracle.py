#!/usr/bin/env python3
"""Oracle for field2d/slot-conductor: 1D diffusion ODE solved by shooting (no hyperbolic functions); Field's factors as self-check.

Usage: python3 tests/reference/field2d/slot-conductor/oracle.py  (exit 0 = case.json agrees)
"""

import math
import sys
from pathlib import Path

_ref = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(_ref / "field2d"), str(_ref)]
import field2d_oracle as fo  # noqa: E402
import oracle_util  # noqa: E402


def compute(inp: dict) -> dict:
    h, b = inp["geometry"]["height"], inp["geometry"]["width"]
    s = inp["materials"]["sigma"]
    assert inp["materials"]["iron"] == "ideal"
    out = []
    for f in inp["frequencies"]:
        z = fo.slot_z_ode(h, b, s, f)
        xi = h / fo.skin_depth(f, s)
        kr, kx = fo.slot_ratios(xi)
        r_dc, x_dc = 1 / (s * b * h), 2 * math.pi * f * fo.MU0 * h / (3 * b)
        assert abs(z.real / r_dc / kr - 1) < 1e-10 and abs(z.imag / x_dc / kx - 1) < 1e-10
        out.append({"r_ohm_per_m": z.real, "l_h_per_m": z.imag / (2 * math.pi * f)})
    return {"results": out}


if __name__ == "__main__":
    oracle_util.run(__file__, compute, rel_tol=1e-9)
