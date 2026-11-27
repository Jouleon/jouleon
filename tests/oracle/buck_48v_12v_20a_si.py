#!/usr/bin/env python3
"""Oracle for the reference case ``topology/buck-48v-12v-20a-si``.

Recomputes the synchronous-buck losses and junction temperatures from first principles and
compares them with ``tests/reference/topology/buck-48v-12v-20a-si/case.json``. Exit code 0 when
every expected value agrees, 1 otherwise. NumPy/SciPy only; Jouleon is neither imported nor run.

Independence from the case's own derivation (closed forms in its README):

- the switch RMS currents come from numerical integration of the piecewise-linear inductor
  current over one switching period (``scipy.integrate.quad``), not from ``I^2 + dI^2/12``;
- the junction temperatures come from a bracketing root finder (``scipy.optimize.brentq``) on the
  steady-state heat balance, not from the closed-form fixed point.
The closed forms are evaluated as well and must agree with the numerical route (self-check).

Usage: python3 tests/oracle/buck_48v_12v_20a_si.py
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
from scipy import integrate, optimize

sys.path.insert(0, str(Path(__file__).resolve().parent))
import oracle_common as oc  # noqa: E402

CASE_ID = "topology/buck-48v-12v-20a-si"

# Device data of the generic library part `example-si-100v` (illustrative values, not a real
# datasheet), restated here as input data in SI units. Same numbers as in the case README.
EXAMPLE_SI_100V = {
    "r_ds_on_25": 4.0e-3,  # Ω at 25 °C
    "alpha": 0.007,  # 1/K, linear TC of R_DS(on)
    "e_on_ref": 60e-6,  # J at i_ref, v_ref
    "e_off_ref": 40e-6,  # J at i_ref, v_ref
    "i_ref": 50.0,  # A
    "v_ref": 50.0,  # V
    "r_th_jc": 0.15 + 0.35,  # K/W, sum of the Foster elements (steady state)
}

# Oracle-vs-case tolerances. Both sides are closed form or converged to machine precision
# (quad: epsabs/epsrel 1e-13, brentq: xtol 1e-13 K), so 1e-9 relative is floating-point slack.
REL_TOL = 1e-9
ABS_TOL = 1e-12


def inductor_current(t: float, period: float, duty: float, i_dc: float, i_pp: float) -> float:
    """Inductor current in A of a CCM buck at time t in s (0 <= t < period).

    Rises linearly from the valley I - dI/2 to the peak I + dI/2 during the on-time D*T
    (V_L = V_in - V_out > 0) and falls back during the off-time (V_L = -V_out).
    """
    i_valley = i_dc - i_pp / 2.0
    t_on = duty * period
    if t < t_on:
        return i_valley + i_pp * t / t_on
    return i_valley + i_pp - i_pp * (t - t_on) / (period - t_on)


def solve(inp: dict, hs: dict, ls: dict) -> dict:
    """Computes the tool-shaped result for a synchronous buck operating point."""
    v_in, v_out = float(inp["v_in"]), float(inp["v_out"])
    i_dc, i_pp = float(inp["i_out"]), float(inp.get("i_ripple", 0.0))
    f_sw, t_a = float(inp["f_sw"]), float(inp.get("t_ambient", 25.0))
    r_ca = float(inp["r_th_case_ambient"])

    # 1. Volt-second balance on the ideal inductor: (V_in - V_out)·D·T = V_out·(1 - D)·T.
    duty = v_out / v_in
    period = 1.0 / f_sw
    t_on = duty * period

    # 2. Mean square switch currents by numerical integration over one period.
    def sq(t: float) -> float:
        return inductor_current(t, period, duty, i_dc, i_pp) ** 2

    opts = {"epsabs": 1e-13, "epsrel": 1e-13, "limit": 200}
    i2_hs = integrate.quad(sq, 0.0, t_on, **opts)[0] / period
    i2_ls = integrate.quad(sq, t_on, period, **opts)[0] / period
    # Self-check against the closed form D·(I^2 + dI^2/12).
    i2_l = i_dc**2 + i_pp**2 / 12.0
    assert math.isclose(i2_hs, duty * i2_l, rel_tol=1e-11), (i2_hs, duty * i2_l)
    assert math.isclose(i2_ls, (1 - duty) * i2_l, rel_tol=1e-11), (i2_ls, (1 - duty) * i2_l)

    # 3. High side switches hard: turn-on at the valley, turn-off at the peak current, at V_in.
    #    Energies scale linearly with current and voltage from the datasheet point.
    i_on = inductor_current(0.0, period, duty, i_dc, i_pp)  # valley, start of the on-time
    i_off = i_on + i_pp  # peak, end of the on-time (current rose by dI during D·T)
    p_sw_hs = (
        f_sw
        * (hs["e_on_ref"] * i_on / hs["i_ref"] + hs["e_off_ref"] * i_off / hs["i_ref"])
        * (v_in / hs["v_ref"])
    )
    # Low side: synchronous rectifier, turns on and off at zero voltage -> no switching loss.
    p_sw_ls = 0.0

    # 4. Steady-state heat balance T_j = T_a + R_th,ja · P(T_j) with
    #    P(T) = P_sw + I_rms^2 · R_25 · (1 + alpha·(T - 25 °C)).
    def t_j_of(dev: dict, i2: float, p_sw: float) -> tuple[float, float]:
        r_ja = dev["r_th_jc"] + r_ca

        def p_cond(t: float) -> float:
            return i2 * dev["r_ds_on_25"] * (1.0 + dev["alpha"] * (t - 25.0))

        def balance(t: float) -> float:
            return t - t_a - r_ja * (p_sw + p_cond(t))

        k = r_ja * i2 * dev["r_ds_on_25"] * dev["alpha"]  # loop gain dT/dT of the coupling
        if k >= 1.0:
            raise ValueError(f"thermal runaway: loop gain {k} >= 1")
        # balance(t_a) <= 0; balance(hi) > 0 for hi far enough above (slope 1 - k > 0).
        hi = t_a + 10.0
        while balance(hi) <= 0.0:
            hi = t_a + 2.0 * (hi - t_a)
        t_j = optimize.brentq(balance, t_a, hi, xtol=1e-13, rtol=4 * np.finfo(float).eps, maxiter=200)
        # Self-check against the closed form of the linear fixed point.
        p_c0 = i2 * dev["r_ds_on_25"]
        closed = (t_a + r_ja * (p_sw + p_c0 * (1 - 25 * dev["alpha"]))) / (1 - k)
        assert math.isclose(t_j, closed, rel_tol=1e-12), (t_j, closed)
        return t_j, p_cond(t_j)

    t_hs, p_c_hs = t_j_of(hs, i2_hs, p_sw_hs)
    t_ls, p_c_ls = t_j_of(ls, i2_ls, p_sw_ls)
    total = p_c_hs + p_sw_hs + p_c_ls + p_sw_ls
    return {
        "duty": duty,
        "high_side": {"conduction_w": p_c_hs, "switching_w": p_sw_hs, "t_j_c": t_hs},
        "low_side": {"conduction_w": p_c_ls, "switching_w": p_sw_ls, "t_j_c": t_ls},
        "total_w": total,
        "efficiency_switches_only": v_out * i_dc / (v_out * i_dc + total),
    }


def main() -> int:
    case = oc.load_case(CASE_ID)
    inp = case["input"]
    parts = {"example-si-100v": EXAMPLE_SI_100V}
    computed = solve(inp, parts[inp["high_side"]], parts[inp["low_side"]])
    return oc.report(CASE_ID, oc.compare(case, computed, REL_TOL, ABS_TOL))


if __name__ == "__main__":
    oc.main_exit(main())
