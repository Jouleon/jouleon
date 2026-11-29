#!/usr/bin/env python3
"""Oracle for losses/copper-tc: DC winding loss at 120 °C with the IEC 60028 copper TC.

Route: R(T)/R(20 °C) from the inferred-zero-resistance form (T0 + T)/(T0 + 20 °C),
T0 = 1/α20 − 20 °C = 234.45 °C, and P from a quadrature of R·i(t)² over a period of the DC
current, instead of R20·(1 + α20·(T − 20 °C)) and I²·R that case.json stores (self-check).

Usage: python3 tests/reference/losses/copper-tc/oracle.py  (exit 0 = case.json agrees)
"""

import sys
from pathlib import Path

from scipy import integrate

_ref = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(_ref / "losses"), str(_ref)]
import magnetics_oracle as mo  # noqa: E402
import oracle_util  # noqa: E402


def compute(inp: dict) -> dict:
    w = inp["winding"]
    assert w["conductor"] == "copper" and "f_r" not in w  # library copper, F_R ≡ 1
    t = w["t_winding"]
    ratio = mo.r_ratio_inferred_zero(t)
    assert abs(ratio - (1 + 0.00393 * (t - 20))) < 1e-14
    r = w["r_dc_20"] * ratio
    cur = w["current"]
    assert cur["kind"] == "dc"
    p = integrate.quad(lambda _t: r * cur["i"] ** 2, 0.0, 1.0)[0]
    assert abs(p - cur["i"] ** 2 * r) < 1e-12 * p
    rho = mo.RHO20_CU * ratio
    assert abs(rho / mo.rho_copper(t) - 1) < 1e-14
    return {"winding": {"rho_ohm_m": rho, "r_dc_ohm": r, "p_dc_w": p, "p_ac_w": 0.0, "p_winding_w": p}}


if __name__ == "__main__":
    oracle_util.run(__file__, compute, rel_tol=1e-12, abs_tol=1e-15)
