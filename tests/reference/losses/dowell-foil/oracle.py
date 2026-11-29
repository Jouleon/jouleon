#!/usr/bin/env python3
"""Oracle for losses/dowell-foil: Dowell R_ac/R_dc of a 4-layer copper foil winding.

Route: per layer a numerical solve of the 1D diffusion equation H'' = jωμ0σ·H with Ampère's
boundary values (p − 1)·H1 and p·H1 (DOP853 shooting, loss from ∫|H'|²), instead of the
φ1/φ2 closed form that case.json stores (asserted as a self-check). δ from ρ20 of the input.

Usage: python3 tests/reference/losses/dowell-foil/oracle.py  (exit 0 = case.json agrees)
"""

import math
import sys
from pathlib import Path

_ref = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(_ref / "losses"), str(_ref)]
import magnetics_oracle as mo  # noqa: E402
import oracle_util  # noqa: E402


def compute(inp: dict) -> dict:
    w = inp["winding"]
    assert w["t_winding"] == 20  # ρ = ρ20: the case does not depend on the TC
    rho = mo.rho_copper(w["t_winding"], w["conductor"]["rho_20"], w["conductor"]["alpha_20"])
    r_dc = w["r_dc_20"]
    fr = w["f_r"]
    assert fr["kind"] == "dowell"
    m, h, eta = fr["layers"], fr["thickness"], fr["porosity"]
    assert eta == 1.0  # foil fills the window height; the ODE route below assumes it
    out = []
    for f in w["report_frequencies"]:
        delta = math.sqrt(eta) * h / mo.skin_depth(f, rho)
        closed = mo.dowell_closed(delta, m)
        if delta < 0.01:
            # The closed form cancels here (cosh 2Δ − cos 2Δ ≈ 4Δ², rounding ~6e-11 relative on
            # F_R − 1 at Δ = 1e-3), so the low-Δ series is the accurate route:
            # F_R = 1 + (5m² − 1)/45·Δ⁴ + O(Δ⁸), the O(Δ⁸) term < 1e-23 here.
            num = 1 + (5 * m * m - 1) / 45 * delta**4
            assert abs(num - closed) < 1e-10, (f, num, closed)
        else:
            num = mo.dowell_ode(h, rho, f, m)
            assert abs(num / closed - 1) < 1e-10, (f, num, closed)
        out.append({"f_hz": f, "f_r": num, "r_ac_ohm": num * r_dc})
    return {"winding": {"r_dc_ohm": r_dc, "r_ac": out}}


if __name__ == "__main__":
    # ODE at rtol 1e-12 and the Δ⁴ series (error < 1e-23) vs. case values: 1e-9 is slack.
    oracle_util.run(__file__, compute, rel_tol=1e-9)
