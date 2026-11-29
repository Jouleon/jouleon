#!/usr/bin/env python3
"""Oracle for transient/rlc-ringdown: precharged C discharging through a series R-L.

Route: solve_ivp (DOP853, rtol 1e-12) of the two-state ODE with events at the zero crossings of
v_c (spacing π/ω_d) and at i_L = 0 (extrema of v_c); ω_d from the mean crossing spacing, α from a
least-squares fit of ln|v_c| at the extrema. Self-check against ω_d = √(1/(LC) − (R/(2L))²),
α = R/(2L). The trapezoidal eigenvalue error at dt_max (README) is evaluated too.

Usage: python3 tests/reference/transient/rlc-ringdown/oracle.py  (exit 0 = case.json agrees)
"""

import math
import sys
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).resolve().parents[2])]
import numpy as np  # noqa: E402
import oracle_util  # noqa: E402
from scipy import integrate  # noqa: E402


def compute(inp: dict) -> dict:
    el = {e["name"]: e for e in inp["circuit"]["elements"]}
    r, l_, c = el["R1"]["r"], el["L1"]["l"], el["C1"]["c"]
    x0 = [el["C1"]["v0"], el["L1"].get("i0", 0.0)]
    # states [v_c, i_L], i_L flows from n1 through R1 and L1 to ground (discharges C1)
    a = np.array([[0.0, -1.0 / c], [1.0 / l_, -r / l_]])
    v_final = inp["measures"][0]["final_value"]
    zc = lambda t, x: x[0] - v_final  # noqa: E731
    ext = lambda t, x: x[1]  # noqa: E731
    sol = integrate.solve_ivp(lambda t, x: a @ x, (0.0, inp["t_stop"]), x0, method="DOP853",
                              rtol=1e-12, atol=1e-15, events=[zc, ext], dense_output=True)
    t_zc = sol.t_events[0]
    t_ex = sol.t_events[1][sol.t_events[1] > 0.0]
    t_ex = np.concatenate([[0.0], t_ex])  # t = 0 is an extremum (i_L(0) = 0)
    d_ex = np.abs(sol.sol(t_ex)[0] - v_final)
    omega_d = math.pi / np.mean(np.diff(t_zc))
    alpha = -np.polyfit(t_ex, np.log(d_ex), 1)[0]
    closed_wd, closed_a = math.sqrt(1 / (l_ * c) - (r / (2 * l_)) ** 2), r / (2 * l_)
    assert math.isclose(omega_d, closed_wd, rel_tol=1e-9), (omega_d, closed_wd)
    assert math.isclose(alpha, closed_a, rel_tol=1e-9), (alpha, closed_a)
    # Trapezoidal rule at dt_max: discrete eigenvalue z = (1 + λh/2)/(1 − λh/2), λ_eq = ln z / h.
    h = inp["dt_max"]
    lam = complex(-closed_a, closed_wd)
    lam_eq = np.log((1 + lam * h / 2) / (1 - lam * h / 2)) / h
    print(f"{len(t_zc)} crossings, {len(t_ex)} extrema; trapezoidal at dt = {h:g} s: "
          f"rel. error alpha {abs(-lam_eq.real / closed_a - 1):.2e}, "
          f"omega_d {abs(lam_eq.imag / closed_wd - 1):.2e}")
    return {"measures": {"ring": {"omega_d_rad_s": omega_d, "alpha_per_s": alpha}}}


if __name__ == "__main__":
    # Event location and polyfit reproduce the closed form to ~1e-11.
    oracle_util.run(__file__, compute, rel_tol=1e-9, abs_tol=1e-12)
