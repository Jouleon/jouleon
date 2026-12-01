#!/usr/bin/env python3
"""Oracle for field2d/custom-axisym-loop-l: self inductance of a circular loop of round wire
(uniform current density, DC).

Stored value: Rosa & Grover, closed form for a circular ring of circular cross-section,
L = μ0·R·[(1 + a²/(8R²))·ln(8R/a) − 7/4 + a²/(24R²)] (thin-ring limit μ0·R·(ln(8R/a) − 7/4),
GMD of a disk a·e^(−1/4)).

Independent route (self-check, ~10 s): L = (1/A²)∬∬ M(r1, z1; r2, z2) dA1 dA2 with Maxwell's
filament mutual inductance M = μ0·√(r1·r2)·[(2/k − k)·K(k) − (2/k)·E(k)],
k² = 4·r1·r2/((r1 + r2)² + (z1 − z2)²) (scipy.special.ellipk/ellipe), inner integral in polar
coordinates around the outer point (removes the log singularity), outer Gauss–Legendre ×
trapezoid in the cross-section. Must agree with the closed form to 1e-5.

Usage: python3 tests/reference/field2d/custom-axisym-loop-l/oracle.py  (exit 0 = case.json agrees)
"""

import math
import sys
import warnings
from pathlib import Path

import numpy as np
from scipy import integrate, special

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import oracle_util  # noqa: E402

MU0 = 1.25663706212e-6  # H/m, CODATA 2018


def rosa(r_loop: float, a: float) -> float:
    x = math.log(8 * r_loop / a)
    q = a * a / (r_loop * r_loop)
    return MU0 * r_loop * ((1 + q / 8) * x - 1.75 + q / 24)


def filament_m(r1, z1, r2, z2):
    m = min(4 * r1 * r2 / ((r1 + r2) ** 2 + (z1 - z2) ** 2), 1 - 1e-16)
    k = math.sqrt(m)
    return MU0 * math.sqrt(r1 * r2) * ((2 / k - k) * special.ellipk(m) - 2 / k * special.ellipe(m))


def quadrature(r_loop: float, a: float, n_r: int = 12, n_t: int = 24) -> float:
    def flux(r, z):
        x0, y0 = r - r_loop, z

        def smax(phi):
            b = x0 * math.cos(phi) + y0 * math.sin(phi)
            return -b + math.sqrt(b * b - (x0 * x0 + y0 * y0 - a * a))

        f = lambda s, phi: filament_m(r, z, r + s * math.cos(phi), z + s * math.sin(phi)) * s if s > 0 else 0.0
        return integrate.dblquad(f, 0, 2 * math.pi, 0, smax, epsabs=0, epsrel=1e-9)[0] / (math.pi * a * a)

    xr, wr = np.polynomial.legendre.leggauss(n_r)
    rho, w_rho = 0.5 * a * (xr + 1), 0.5 * a * wr
    w_t = 2 * math.pi / n_t
    tot = 0.0
    for i in range(n_r):
        for j in range(n_t // 2 + 1):  # z → −z symmetry
            w = 1 if j in (0, n_t // 2) else 2
            th = 2 * math.pi * j / n_t
            tot += w * flux(r_loop + rho[i] * math.cos(th), rho[i] * math.sin(th)) * rho[i] * w_rho[i] * w_t
    return tot / (math.pi * a * a)


def compute(inp: dict) -> dict:
    model = inp["model"]
    assert model["model_kind"]["kind"] == "axisymmetric"
    wire = next(s for s in model["shapes"] if s["name"] == "wire")
    (cond,) = model["conductors"]
    assert cond["kind"] == "stranded" and cond["turns"] == 1
    r_loop, a = wire["center"][0], wire["radius"]
    assert wire["center"][1] == 0.0
    l_closed = rosa(r_loop, a)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        l_num = quadrature(r_loop, a)
    print(f"  closed form {l_closed:.10g} H, filament quadrature {l_num:.10g} H ({l_num / l_closed - 1:+.1e})")
    assert abs(l_num / l_closed - 1) < 1e-5
    return {"results": [{"f_hz": 0.0, "l_matrix_h": [[l_closed]]}]}


if __name__ == "__main__":
    oracle_util.run(__file__, compute, rel_tol=1e-12, abs_tol=0.0)
