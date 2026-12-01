#!/usr/bin/env python3
"""Oracle for field2d/f6-wire-insulation-convection: radial conduction through a heated wire,
an insulation shell and a convective surface (series thermal resistances), cross-checked by
integrating the radial ODE −(1/r)(r·λ·T')' = q with solve_bvp.

Usage: python3 tests/reference/field2d/f6-wire-insulation-convection/oracle.py  (exit 0 = case.json agrees)
"""

import math
import sys
from pathlib import Path

import numpy as np
from scipy import integrate

_ref = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(_ref)]
import oracle_util  # noqa: E402


def profile(inp: dict):
    g, m, b = inp["geometry"], inp["materials"], inp["boundary"]
    r1, r2 = g["r_wire"], g["r_insulation"]
    l1, l2 = m["lambda_wire"], m["lambda_insulation"]
    h, t_amb, q = b["h"], b["t_amb"], inp["q"]
    qp = q * math.pi * r1 * r1  # W/m
    t_r2 = t_amb + qp / (2 * math.pi * r2 * h)  # convection: Q' = h·2πr2·(T(r2) − T_amb)
    t_r1 = t_r2 + qp / (2 * math.pi * l2) * math.log(r2 / r1)  # cylindrical wall

    def t(r):
        if r <= r1:
            return t_r1 + q * (r1 * r1 - r * r) / (4 * l1)
        return t_r1 - qp / (2 * math.pi * l2) * math.log(r / r1)

    return t, r1, r2, qp, (l1, l2, h, t_amb, q)


def ode_check(t, r1, r2, consts):
    """Independent route: shoot the radial ODE in (T, heat flow Φ = −λ·T'·2πr) per layer."""
    l1, l2, h, t_amb, q = consts

    def rhs(r, y):
        lam = l1 if r < r1 else l2
        src = q if r < r1 else 0.0
        return [-y[1] / (2 * math.pi * r * lam), src * 2 * math.pi * r]

    def run(t0):
        s1 = integrate.solve_ivp(rhs, [1e-12, r1], [t0, 0.0], rtol=1e-12, atol=1e-14)
        s2 = integrate.solve_ivp(rhs, [r1, r2], s1.y[:, -1], rtol=1e-12, atol=1e-14)
        tw, phi = s2.y[:, -1]
        return phi - h * 2 * math.pi * r2 * (tw - t_amb), tw

    # the mismatch is affine in T(0): two shots solve it
    a0, _ = run(0.0)
    a1, _ = run(1.0)
    t0 = -a0 / (a1 - a0)
    _, tw = run(t0)
    assert abs(t0 - t(0.0)) < 1e-8 and abs(tw - t(r2)) < 1e-8, (t0, t(0.0), tw, t(r2))


def compute(inp: dict) -> dict:
    t, r1, r2, qp, consts = profile(inp)
    ode_check(t, r1, r2, consts)
    mean = []
    for lo, hi in [(0.0, r1), (r1, r2)]:
        v, _ = integrate.quad(lambda r: t(r) * 2 * math.pi * r, lo, hi, epsabs=0, epsrel=1e-13)
        mean.append({"t_c": v / (math.pi * (hi * hi - lo * lo))})
    return {
        "points": [{"t_c": t(math.hypot(x, y))} for x, y in inp["points"]],
        "t_max_c": t(0.0),
        "region_mean_t_c": mean,
        "boundaries": [{"heat_w_per_m": qp}],
        "source_w_per_m": qp,
    }


if __name__ == "__main__":
    np.seterr(all="raise")
    oracle_util.run(__file__, compute, rel_tol=1e-9)
