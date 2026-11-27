#!/usr/bin/env python3
"""Oracle for topology/half-bridge-m0: MOSFET half-bridge leg with sine PWM.

Route: numerical integration over one output period (scipy.integrate.quad) of the local
switching-period averages, instead of the closed forms in README.md (checked as self-check).

Usage: python3 tests/reference/topology/half-bridge-m0/oracle.py  (exit 0 = case.json agrees)
"""

import math
import sys
from pathlib import Path

from scipy import integrate

_ref = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(_ref / "topology"), str(_ref)]
import buck_oracle  # noqa: E402  (example part data and the junction-temperature root finder)
import oracle_util  # noqa: E402

TWO_PI = 2.0 * math.pi
OPTS = dict(epsabs=1e-13, epsrel=1e-13, limit=400)


def compute(inp: dict) -> dict:
    v_dc, i_pk, m = float(inp["v_dc"]), float(inp["i_peak"]), float(inp["m"])
    phi = math.acos(float(inp["cos_phi"]))
    f_sw, t_a, r_ca = float(inp["f_sw"]), float(inp["t_ambient"]), float(inp["r_th_case_ambient"])
    hs, ls = buck_oracle.PARTS[inp["high_side"]], buck_oracle.PARTS[inp["low_side"]]

    def d(th):  # high-side duty cycle, reference u = m·(V_dc/2)·sin θ
        return 0.5 * (1.0 + m * math.sin(th))

    def i(th):  # phase current out of the midpoint, lagging by φ
        return i_pk * math.sin(th - phi)

    # Mean-square switch currents: the channel conducts both directions (synchronous).
    i2_hs = integrate.quad(lambda th: i(th) ** 2 * d(th), 0.0, TWO_PI, **OPTS)[0] / TWO_PI
    i2_ls = integrate.quad(lambda th: i(th) ** 2 * (1 - d(th)), 0.0, TWO_PI, **OPTS)[0] / TWO_PI
    assert math.isclose(i2_hs, i_pk**2 / 4, rel_tol=1e-11)
    assert math.isclose(i2_ls, i_pk**2 / 4, rel_tol=1e-11)

    # Hard switching: high side while i > 0 (θ in (φ, φ + π)), low side while i < 0.
    # Energy per switching period ∝ |i|·V_dc (linear scaling from the datasheet point).
    mean_pos = integrate.quad(lambda th: max(i(th), 0.0), phi, phi + math.pi, **OPTS)[0] / TWO_PI
    mean_neg = integrate.quad(lambda th: max(-i(th), 0.0), phi + math.pi, phi + TWO_PI,
                              **OPTS)[0] / TWO_PI
    assert math.isclose(mean_pos, i_pk / math.pi, rel_tol=1e-11)

    def p_sw(dev, mean_i):
        return f_sw * (dev["e_on"] + dev["e_off"]) * mean_i / dev["i_ref"] * v_dc / dev["v_ref"]

    out = {}
    total = 0.0
    for name, dev, i2, mean_i in (("high_side", hs, i2_hs, mean_pos),
                                  ("low_side", ls, i2_ls, mean_neg)):
        psw = p_sw(dev, mean_i)
        p_c0 = i2 * dev["r_25"]
        t_j = buck_oracle.junction_temperature(t_a, dev["r_th_jc"] + r_ca, psw, p_c0,
                                               dev["alpha"])
        pc = p_c0 * (1 + dev["alpha"] * (t_j - 25.0))
        out[name] = {"conduction_w": pc, "switching_w": psw, "t_j_c": t_j}
        total += pc + psw
    out["total_w"] = total
    return out


if __name__ == "__main__":
    # Quadrature to 1e-13 vs. closed-form case values: 1e-9 relative is rounding slack.
    oracle_util.run(__file__, compute, rel_tol=1e-9, abs_tol=1e-12)
