#!/usr/bin/env python3
"""Oracle for losses/steinmetz-fit-range-f-outside: original Steinmetz P_v = k·f^α·B̂^β for a sine
flux (iGSE identity of losses/steinmetz-ige-sine) and the fit-range check of the warning.

The fit range and Steinmetz values of the generic library material example-ferrite are written
out here (jouleon-library builtin_magnetic_materials, illustrative values, no datasheet):
k = 1.5 W/m³, α = 1.4, β = 2.5, f 20 kHz … 500 kHz, B̂ 0.02 … 0.3 T.

Usage: python3 tests/reference/losses/steinmetz-fit-range-f-outside/oracle.py  (exit 0 = case.json agrees)
"""

import math
import sys
from pathlib import Path

_ref = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(_ref / "losses"), str(_ref)]
import magnetics_oracle as mo  # noqa: E402
import oracle_util  # noqa: E402

EXAMPLE_FERRITE = {
    "steinmetz": {"k": 1.5, "alpha": 1.4, "beta": 2.5},
    "fit_range": {"f_min": 20e3, "f_max": 500e3, "b_peak_min": 0.02, "b_peak_max": 0.3},
}


def compute(inp: dict) -> dict:
    c = inp["core"]
    mat = EXAMPLE_FERRITE if c.get("material") == "example-ferrite" else c
    s, r = mat["steinmetz"], mat["fit_range"]
    fl = c["flux"]
    assert fl["kind"] == "sine"
    f, b = fl["f"], fl["b_peak"]
    p_v = mo.steinmetz(s["k"], s["alpha"], s["beta"], f, b)
    # iGSE route (quadrature of |dB/dt|^α), must equal the Steinmetz value for a sine
    w = 2 * math.pi * f
    p_igse = mo.igse_waveform_quad(s["k"], s["alpha"], s["beta"], lambda t: b * math.sin(w * t),
                                   lambda t: b * w * math.cos(w * t), 1 / f,
                                   breaks=(0.25 / f, 0.75 / f))
    assert abs(p_igse / p_v - 1) < 1e-9
    warn = []
    if not r["f_min"] <= f <= r["f_max"]:
        warn.append("fit range")
    if not r["b_peak_min"] <= b <= r["b_peak_max"]:
        warn.append("fit range")
    case = oracle_util.load_case(__file__)
    assert bool(warn) == bool(case["expect_warnings"]), (warn, case["expect_warnings"])
    return {"core": {"p_v_w_per_m3": p_v, "p_core_w": p_v * c["v_e"]}, "total_w": p_v * c["v_e"]}


if __name__ == "__main__":
    # Closed form (two powers): 1e-12 relative is rounding slack.
    oracle_util.run(__file__, compute, rel_tol=1e-12)
