#!/usr/bin/env python3
"""Oracle for field2d/custom-axisym-spheres-c: concentric spheres, C = 4π·ε·a·b/(b − a) from
Gauss's law, cross-checked by the field energy W = ∫ε·E²/2·4π·ρ² dρ (W = C·V²/2), and φ, E at
the points from the quadrature of E = Q/(4π·ε·ρ²).

The sphere radii are the circumradii of the model's half-disc polygons (their vertices lie on
the circle); the polygon's own shortfall is part of the case tolerance, not of the oracle.

Usage: python3 tests/reference/field2d/custom-axisym-spheres-c/oracle.py  (exit 0 = agrees)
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
    radius = {s["name"]: max(math.hypot(r, z) for r, z in s["vertices"]) for s in m["shapes"]}
    a, b = radius["ball"], radius["dielectric"]
    eps = fo.EPS0 * next(x["eps_r"] for x in m["materials"] if "eps_r" in x)
    v = next(e["voltage"] for e in m["electrodes"] if not e.get("ground"))
    c = 4 * math.pi * eps * a * b / (b - a)
    q = c * v  # C

    def e_rho(rho: float) -> float:
        return q / (4 * math.pi * eps * rho * rho)

    u, _ = integrate.quad(e_rho, a, b, epsabs=0, epsrel=1e-13)
    assert abs(u / v - 1) < 1e-12
    w, _ = integrate.quad(lambda p: eps * e_rho(p) ** 2 / 2 * 4 * math.pi * p * p, a, b, epsabs=0, epsrel=1e-13)
    assert abs(w / (0.5 * c * v * v) - 1) < 1e-11
    points = []
    for r, z in inp["points"]:
        rho = math.hypot(r, z)
        phi, _ = integrate.quad(e_rho, rho, b, epsabs=0, epsrel=1e-13)  # shell at 0 V
        e = e_rho(rho)
        points.append({"phi_v": phi, "e_r_v_per_m": e * r / rho, "e_z_v_per_m": e * z / rho, "e_abs_v_per_m": e})
    return {"c_matrix_f": [[c]], "energy_j": [w / (v * v)], "voltages_v": [v], "points": points}


if __name__ == "__main__":
    oracle_util.run(__file__, compute, rel_tol=1e-9, abs_tol=1e-9)
