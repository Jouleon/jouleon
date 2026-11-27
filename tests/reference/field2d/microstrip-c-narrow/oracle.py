#!/usr/bin/env python3
"""Oracle for field2d/microstrip-c-narrow: Hammerstad–Jensen, cross-checked by a spectral-domain Galerkin solution.

Usage: python3 tests/reference/field2d/microstrip-c-narrow/oracle.py  (exit 0 = case.json agrees)
"""

import math
import sys
from pathlib import Path

_ref = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(_ref / "field2d"), str(_ref)]
import field2d_oracle as fo  # noqa: E402
import oracle_util  # noqa: E402


def compute(inp: dict) -> dict:
    g, er = inp["geometry"], inp["materials"]["eps_r"]
    assert g["strip_thickness"] == 0.0  # H-J eqs. (2)-(4) are for t = 0
    hj = fo.hammerstad_jensen(g["width"], g["height"], er)
    # independent route: method of moments with the exact layered Green function
    c_mom = fo.microstrip_c_mom(g["width"], g["height"], er)
    c0_mom = fo.microstrip_c_mom(g["width"], g["height"], 1.0)
    # H-J accuracy: Z01 0.01 %, eps_eff 0.2 % (paper); MoM truncation and tail ~1e-4
    assert abs(c0_mom / hj["c0_per_m"] - 1) < 5e-4, (c0_mom, hj)
    assert abs(c_mom / hj["c_per_m"] - 1) < 3e-3, (c_mom, hj)
    print(f"  MoM: C' {c_mom:.6e} F/m ({c_mom / hj['c_per_m'] - 1:+.2e}), C'_air {c0_mom:.6e} F/m ({c0_mom / hj['c0_per_m'] - 1:+.2e})")
    return {"c_matrix_f_per_m": [[hj["c_per_m"]]], "c_air_f_per_m": hj["c0_per_m"], "eps_eff": hj["eps_eff"], "z0_ohm": hj["z0_ohm"]}


if __name__ == "__main__":
    # the case stores the H-J values; the oracle recomputes them exactly (MoM agreement asserted)
    oracle_util.run(__file__, compute, rel_tol=1e-9)
