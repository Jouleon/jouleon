#!/usr/bin/env python3
"""Oracle for field2d/round-wire-skin: numerical solution of the radial diffusion ODE (no Bessel functions).

Usage: python3 tests/reference/field2d/round-wire-skin/oracle.py  (exit 0 = case.json agrees)
"""

import math
import sys
from pathlib import Path

_ref = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(_ref / "field2d"), str(_ref)]
import field2d_oracle as fo  # noqa: E402
import oracle_util  # noqa: E402


def compute(inp: dict) -> dict:
    a, rr = inp["geometry"]["radius"], inp["geometry"]["r_return"]
    s = inp["materials"]["sigma"]
    r_dc = 1 / (s * math.pi * a * a)
    out = []
    for f in inp["frequencies"]:
        z = fo.round_wire_z_ode(a, s, f)
        assert abs(z / fo.round_wire_z(a, s, f) - 1) < 1e-10  # Bessel closed form
        x = a / fo.skin_depth(f, s)
        if x < 0.6:  # low-frequency limit 1 + x⁴/48 (next term O(x⁸))
            assert abs(z.real / r_dc - (1 + x**4 / 48)) < 1e-5
        if x > 9:  # high-frequency limit x/2 + 1/4 (+ O(1/x))
            assert abs(z.real / r_dc / (x / 2 + 0.25) - 1) < 5e-3
        l_ext = fo.MU0 / (2 * math.pi) * math.log(rr / a)  # H = I/(2πr) between a and r_return
        out.append({"r_ohm_per_m": z.real, "l_h_per_m": z.imag / (2 * math.pi * f) + l_ext})
    return {"results": out}


if __name__ == "__main__":
    # DOP853 at rtol 1e-12 agrees with the Bessel form to ~1e-13
    oracle_util.run(__file__, compute, rel_tol=1e-9)
