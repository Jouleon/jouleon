#!/usr/bin/env python3
"""Oracle for field2d/microstrip-field-gauss: Gauss's law on the microstrip field map,
∮ D·n ds around the strip = Q' = C'·V.

C' by the spectral-domain Galerkin method of moments (field2d_oracle.microstrip_c_mom, exact
layered Green function), cross-checked against Hammerstad–Jensen (≤ 0.3 %).

Usage: python3 tests/reference/field2d/microstrip-field-gauss/oracle.py  (exit 0 = case.json agrees)
"""

import sys
from pathlib import Path

_ref = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(_ref / "field2d"), str(_ref)]
import field2d_oracle as fo  # noqa: E402
import oracle_util  # noqa: E402


def compute(inp: dict) -> dict:
    g, er, v = inp["geometry"], inp["materials"]["eps_r"], inp["voltage"]
    assert g["strip_thickness"] == 0.0
    c_mom = fo.microstrip_c_mom(g["width"], g["height"], er)
    hj = fo.hammerstad_jensen(g["width"], g["height"], er)
    assert abs(c_mom / hj["c_per_m"] - 1) < 3e-3, (c_mom, hj)
    print(f"  C' MoM {c_mom:.9e} F/m, H-J {hj['c_per_m']:.9e} F/m ({c_mom / hj['c_per_m'] - 1:+.2e})")
    # Gauss: the charge per unit length on the strip equals C'·V; mismatch of the exact field 0
    return {"gauss": {"c_f_per_m": c_mom, "charge_c_per_m": c_mom * v, "mismatch": 0.0}}


if __name__ == "__main__":
    # The case stores the MoM values; recomputed by the same quadrature: 1e-9 is slack.
    oracle_util.run(__file__, compute, rel_tol=1e-9, abs_tol=1e-15)
