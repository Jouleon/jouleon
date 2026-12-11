#!/usr/bin/env python3
"""Oracle for field2d/custom-axisym-cylinder-c: cylindrical capacitor of length L with insulating
end faces, C = 2π·ε·L/ln(b/a) from Gauss's law, cross-checked by the field energy
W = ∫ε·E²/2·2π·r·L dr (W = C·V²/2), and φ, E at the points from the quadrature of
E = Q/(2π·ε·L·r).

Usage: python3 tests/reference/field2d/custom-axisym-cylinder-c/oracle.py  (exit 0 = agrees)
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
    m = inp["model"]
    shape = {s["name"]: s for s in m["shapes"]}
    a, b = shape["rod"]["x1"], shape["dielectric"]["x1"]
    length = shape["dielectric"]["y1"] - shape["dielectric"]["y0"]
    eps = fo.EPS0 * next(x["eps_r"] for x in m["materials"] if "eps_r" in x)
    v = next(e["voltage"] for e in m["electrodes"] if not e.get("ground"))
    c = 2 * math.pi * eps * length / math.log(b / a)
    q = c * v  # C

    def e_r(r: float) -> float:
        return q / (2 * math.pi * eps * length * r)

    u, _ = integrate.quad(e_r, a, b, epsabs=0, epsrel=1e-13)
    assert abs(u / v - 1) < 1e-12
    w, _ = integrate.quad(lambda r: eps * e_r(r) ** 2 / 2 * 2 * math.pi * r * length, a, b, epsabs=0, epsrel=1e-13)
    assert abs(w / (0.5 * c * v * v) - 1) < 1e-11
    points = []
    for r, _z in inp["points"]:
        phi, _ = integrate.quad(e_r, r, b, epsabs=0, epsrel=1e-13)  # tube at 0 V
        points.append({"phi_v": phi, "e_r_v_per_m": e_r(r), "e_z_v_per_m": 0.0})
    return {"c_matrix_f": [[c]], "energy_j": [w / (v * v)], "points": points}


if __name__ == "__main__":
    oracle_util.run(__file__, compute, rel_tol=1e-9, abs_tol=1e-9)
