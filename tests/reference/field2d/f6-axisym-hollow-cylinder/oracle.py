#!/usr/bin/env python3
"""Oracle for field2d/f6-axisym-hollow-cylinder: axisymmetric F6, hollow cylinder with fixed
inner and outer temperatures, no source.

Closed form (Incropera, Fundamentals of Heat and Mass Transfer, 6th ed., §3.3.1):
T(r) = T_i + (T_o − T_i)·ln(r/r_i)/ln(r_o/r_i), heat flow through the wall (whole body of
revolution, height H) Q = 2π·λ·H·(T_i − T_o)/ln(r_o/r_i). Sign as in every F6 result (heat_w
positive = leaving the domain): it enters at the hot inner face (−Q) and leaves at the outer
face (+Q). Volume-weighted region mean (weight 2π·r):
T̄ = ∫T·r dr / ∫r dr, with ∫ln(r/r_i)·r dr = r²/2·ln(r/r_i) − r²/4; checked against a
scipy quad of the profile. No Jouleon.

Usage: python3 tests/reference/field2d/f6-axisym-hollow-cylinder/oracle.py  (exit 0 = case.json agrees)
"""

import math
import sys
from pathlib import Path

from scipy import integrate

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import oracle_util  # noqa: E402


def compute(inp: dict) -> dict:
    m = inp["model"]
    assert m["model_kind"]["kind"] == "axisymmetric"
    (mat,) = m["materials"]
    lam = mat["lambda"]
    assert mat.get("q", 0.0) == 0.0
    (shape,) = m["shapes"]
    r_i, r_o = sorted((shape["x0"], shape["x1"]))
    height = abs(shape["y1"] - shape["y0"])
    bc = {b["name"]: b["condition"]["t"] for b in m["boundary_conditions"]}
    t_i, t_o = bc["inner"], bc["outer"]
    ln = math.log(r_o / r_i)

    def t_of(r):
        return t_i + (t_o - t_i) * math.log(r / r_i) / ln

    def prim(r):
        return r * r / 2 * math.log(r / r_i) - r * r / 4

    mean = t_i + (t_o - t_i) / ln * (prim(r_o) - prim(r_i)) / ((r_o**2 - r_i**2) / 2)
    quad = integrate.quad(lambda r: t_of(r) * r, r_i, r_o, epsrel=1e-13)[0] / ((r_o**2 - r_i**2) / 2)
    assert abs(mean - quad) < 1e-10
    q = 2 * math.pi * lam * height * (t_i - t_o) / ln
    return {"points": [{"t_c": t_of(p[0])} for p in inp["points"]],
            "region_mean_t_c": [{"t_c": mean}],
            "boundaries": [{"name": "inner", "heat_w": -q}, {"name": "outer", "heat_w": q}]}


if __name__ == "__main__":
    oracle_util.run(__file__, compute, rel_tol=1e-12, abs_tol=1e-12)
