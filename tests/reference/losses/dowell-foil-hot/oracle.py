#!/usr/bin/env python3
"""Oracle for losses/dowell-foil-hot: Dowell R_ac/R_dc of a 4-layer copper foil winding at
100 °C, with ρ(T) = ρ20·(1 + α20·(T − 20 °C)) in the skin depth.

Route: as losses/dowell-foil (per-layer 1D diffusion ODE, DOP853 shooting, loss from ∫|H'|²),
with σ = 1/ρ(T). The φ1/φ2 closed form is asserted as a self-check. It also prints the values
with ρ20 in δ (the wrong choice), to show that the case separates the two.

Usage: python3 tests/reference/losses/dowell-foil-hot/oracle.py  (exit 0 = case.json agrees)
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
    c = w["conductor"]
    rho = mo.rho_copper(w["t_winding"], c["rho_20"], c["alpha_20"])
    r_dc = w["r_dc_20"] * (1 + c["alpha_20"] * (w["t_winding"] - 20.0))
    fr = w["f_r"]
    assert fr["kind"] == "dowell" and fr["porosity"] == 1.0
    m, h = fr["layers"], fr["thickness"]
    out = []
    for f in w["report_frequencies"]:
        delta = h / mo.skin_depth(f, rho)
        closed = mo.dowell_closed(delta, m)
        num = mo.dowell_ode(h, rho, f, m)
        assert abs(num / closed - 1) < 1e-10, (f, num, closed)
        cold = mo.dowell_closed(h / mo.skin_depth(f, c["rho_20"]), m)
        print(f"  f = {f:g} Hz: Δ = {delta:.6g}, F_R = {num:.12g} (with ρ20 in δ: {cold:.12g}, "
              f"{cold / num - 1:+.2%})")
        out.append({"f_hz": f, "f_r": num, "r_ac_ohm": num * r_dc})
    return {"winding": {"rho_ohm_m": rho, "r_dc_ohm": r_dc, "r_ac": out}}


if __name__ == "__main__":
    # ODE at rtol 1e-12 vs. case values: 1e-9 is slack.
    oracle_util.run(__file__, compute, rel_tol=1e-9)
