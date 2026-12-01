"""Shared oracle of the ``losses/dowell-delta1-m*`` cases: Dowell F_R at Δ = 1 for m = 1 … 5
(issue #192 acceptance 2) and the low-Δ limit at Δ = 0.05.

Three independent routes at Δ = 1 must agree to 1e-10:
1. Dowell 1966 eq. (16) in its original complex form with NumPy complex arithmetic:
   a = (1 + j)·Δ, M = a·coth a, D = 2a·tanh(a/2), F_R = Re M + (m² − 1)/3 · Re D;
2. the real φ1/φ2 form (magnetics_oracle.dowell_closed);
3. a numerical 1D diffusion solve layer by layer (magnetics_oracle.dowell_ode, DOP853).
The stored Δ = 1 value is route 1. At Δ = 0.05 the stored value is the series
1 + (5m² − 1)/45·Δ⁴ (φ1 = 1 + 4Δ⁴/45 + O(Δ⁸), φ2 = Δ⁴/6 + O(Δ⁸)); its distance to the exact
form is checked below 1e-11 (the case tolerance is abs 1e-10).
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[1])]
import magnetics_oracle as mo  # noqa: E402


def dowell_complex(delta: float, m: int) -> float:
    a = (1 + 1j) * delta
    big_m = a / np.tanh(a)
    big_d = 2 * a * np.tanh(a / 2)
    return float((big_m + (m * m - 1) / 3 * big_d).real)


def compute(inp: dict) -> dict:
    w = inp["winding"]
    assert w["t_winding"] == 20
    rho = mo.rho_copper(20.0, w["conductor"]["rho_20"], w["conductor"]["alpha_20"])
    fr = w["f_r"]
    m, h, eta = fr["layers"], fr["thickness"], fr["porosity"]
    out = []
    for f in w["report_frequencies"]:
        delta = math.sqrt(eta) * h / mo.skin_depth(f, rho)
        exact = dowell_complex(delta, m)
        assert abs(exact / mo.dowell_closed(delta, m) - 1) < 1e-10
        if delta > 0.5:
            assert abs(delta - 1) < 1e-12, delta
            assert abs(mo.dowell_ode(h, rho, f, m) / exact - 1) < 1e-9
            val = exact
        else:
            val = 1 + (5 * m * m - 1) / 45 * delta**4
            assert abs(val - exact) < 1e-11, (val, exact)
        out.append({"f_hz": f, "f_r": val, "r_ac_ohm": val * w["r_dc_20"]})
    return {"winding": {"r_dc_ohm": w["r_dc_20"], "r_ac": out}}


def frequency_for(delta: float, h: float, rho: float) -> float:
    """f in Hz with h/δ = Δ (porosity 1): δ = h/Δ, f = ρ/(π·μ0·δ²)."""
    return rho / (math.pi * mo.MU0 * (h / delta) ** 2)
