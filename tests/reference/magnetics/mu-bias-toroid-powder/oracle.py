#!/usr/bin/env python3
"""Oracle for magnetics/mu-bias-toroid-powder: permeability roll-off of an ungapped powder
toroid (issue #282). example-toroid (A_e, l_e of its IEC 60205 constants, restated) with
example-powder (μ_i = 60), N = 40, roll-off μ(H) = μ_i/(1 + (H/H_h)²), H_h = 8000 A/m.

Closed forms (ungapped core, Ampère's law H = N·i/l_e):
- B(H) = μ0·μ_i·H_h·atan(H/H_h) (integral of μ0·μ(H) dH);
- incremental L(I_dc) = N²·A_e·μ0·μ(H_dc)/l_e;
- secant over the ripple L = N·A_e·(B(H_max) − B(H_min))/ΔI;
- μ(H_peak)/μ_i = 1/(1 + (H_peak/H_h)²).

Usage: python3 tests/reference/magnetics/mu-bias-toroid-powder/oracle.py  (exit 0 = case.json agrees)
"""
import math
import sys
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parents[2])]
import oracle_util  # noqa: E402

MU0 = 1.25663706212e-6
A_E = 6.898431601792467e-05  # m², example-toroid (IEC 60205, see design-toroid-ungapped)
L_E = 0.05999539721193456  # m
MU_I = 60.0


def compute(inp: dict) -> dict:
    n = inp["turns"]
    ex = inp["excitation"]
    hh = inp["mu_bias"]["h_half"]
    assert inp["mu_bias"]["exponent"] == 2.0 and inp["gap"] == 0.0
    i_dc, di = ex["i_dc"], ex["delta_i"]
    h = lambda i: n * i / L_E  # noqa: E731
    b = lambda hv: MU0 * MU_I * hh * math.atan(hv / hh)  # noqa: E731
    ratio = lambda hv: 1.0 / (1.0 + (hv / hh) ** 2)  # noqa: E731
    return {
        "result": {
            "h_dc": h(i_dc),
            "l_dc": n ** 2 * A_E * MU0 * MU_I * ratio(h(i_dc)) / L_E,
            "l_secant": n * A_E * (b(h(i_dc + di / 2)) - b(h(i_dc - di / 2))) / di,
            "mu_ratio_peak": ratio(h(i_dc + di / 2)),
        }
    }


if __name__ == "__main__":
    oracle_util.run(__file__, compute, rel_tol=1e-6)
