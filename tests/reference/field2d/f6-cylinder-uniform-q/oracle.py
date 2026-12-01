#!/usr/bin/env python3
"""Oracle for field2d/f6-cylinder-uniform-q: T(r) of a heated cylinder with a fixed surface
temperature (closed form), area mean and heat flow by quadrature as a cross-check.

Usage: python3 tests/reference/field2d/f6-cylinder-uniform-q/oracle.py  (exit 0 = case.json agrees)
"""

import math
import sys
from pathlib import Path

from scipy import integrate

_ref = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(_ref)]
import oracle_util  # noqa: E402


def compute(inp: dict) -> dict:
    m = inp["model"]
    lam, q = m["materials"][0]["lambda"], m["materials"][0]["q"]
    r_out = m["shapes"][0]["radius"]
    t_s = m["boundary_conditions"][0]["condition"]["t"]

    def t(r):  # °C; −(1/r)(r·λT')' = q, T(R) = T_s, T'(0) = 0
        return t_s + q * (r_out**2 - r * r) / (4 * lam)

    pts = [{"t_c": t(math.hypot(x, y))} for x, y in inp["points"]]
    mean_cf = t_s + q * r_out**2 / (8 * lam)
    mean_q, _ = integrate.quad(lambda r: t(r) * 2 * math.pi * r, 0, r_out, epsabs=0, epsrel=1e-13)
    mean_q /= math.pi * r_out**2
    assert abs(mean_q - mean_cf) < 1e-10
    q_tot = q * math.pi * r_out**2  # W/m
    # Fourier at the surface: −λ·T'(R)·2πR = Q'
    assert abs(-lam * (-q * r_out / (2 * lam)) * 2 * math.pi * r_out / q_tot - 1) < 1e-14
    return {
        "points": pts,
        "region_mean_t_c": [{"t_c": mean_cf}],
        "boundaries": [{"heat_w_per_m": q_tot}],
        "source_w_per_m": q_tot,
        "energy_balance_error_w_per_m": 0.0,
    }


if __name__ == "__main__":
    oracle_util.run(__file__, compute, rel_tol=1e-9)
