#!/usr/bin/env python3
"""Oracle for thermal/foster-cauer: exact (rational) continued-fraction Foster -> Cauer conversion;
Z_th(t) of the resulting Cauer ladder from the matrix exponential of its state-space model.

Usage: python3 tests/reference/thermal/foster-cauer/oracle.py  (exit 0 = case.json agrees)
"""

import sys
from pathlib import Path

_ref = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(_ref / "thermal"), str(_ref)]
import numpy as np  # noqa: E402
import oracle_util  # noqa: E402
import thermal_oracle as th  # noqa: E402


def compute(inp: dict) -> dict:
    # Decimal strings of the JSON numbers, so Fraction sees exactly the decimal input.
    r_dec = [repr(float(e["r_th"])) for e in inp["foster"]]
    tau_dec = [repr(float(e["tau"])) for e in inp["foster"]]
    r_k, c_k = th.foster_to_cauer_exact(r_dec, tau_dec)
    r_f, c_f = [float(x) for x in r_k], [float(x) for x in c_k]
    a, b, c = th.cauer_state_space(r_f, c_f)
    # Self-check: the Foster form gives the same Z_th.
    af, bf, cf = th.foster_state_space([float(x) for x in r_dec], [float(x) for x in tau_dec])
    z = []
    for t in inp["times"]:
        zc, zf = th.step_response(a, b, c, t), th.step_response(af, bf, cf, t)
        assert abs(zc - zf) <= 1e-12 * abs(zf) + 1e-18, (t, zc, zf)
        z.append(zc)
    return {
        "r_th": float(sum(r_k)),
        "cauer": [{"r_th": x, "c_th": y} for x, y in zip(r_f, c_f)],
        "z_th": z,
    }


if __name__ == "__main__":
    # Exact rationals and expm vs. stored values: 1e-9 relative is rounding slack.
    oracle_util.run(__file__, compute, rel_tol=1e-9, abs_tol=1e-15)
