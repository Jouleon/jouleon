"""Shared first-principles model of the synchronous buck for the ``topology/buck-*`` oracles.

Independent of Jouleon. Routes (each with its closed form as an internal self-check):

- switch mean-square currents by numerical integration of the inductor current waveform
  (``scipy.integrate.quad``) instead of ``D·(I² + ΔI²/12)``;
- junction temperatures from a bracketing root finder (``scipy.optimize.brentq``) on the
  steady-state heat balance instead of the closed-form linear fixed point.

Model assumptions (stated in every case README):

- CCM including forced CCM (negative valley current in a synchronous buck), ideal inductor,
  lossless duty cycle D = V_out / V_in;
- symmetric hard/soft switching rule of the phase leg (issue #42, same table as
  ``half_bridge_oracle.py``), energies linear in |i| and V_in from the datasheet point:
  at the peak I_p (high side off, low side on): I_p > 0 high-side hard turn-off E_off(I_p),
  low-side ZVS turn-on; I_p < 0 the reverse (low-side hard turn-on E_on(|I_p|)).
  At the valley I_v (low side off, high side on): I_v > 0 high-side hard turn-on E_on(I_v),
  low side turns off into its body diode (0); I_v < 0 (forced CCM) high-side ZVS turn-on (the
  negative current has already charged the switch node to V_in), low-side hard turn-off
  E_off(|I_v|). At exactly 0 A no energy is counted;
- R_DS(on)(T) = R_25·(1 + α·(T − 25 °C)); each switch has its own path R_th,ja = R_th,jc + R_th,ca.
"""

from __future__ import annotations

import math

import numpy as np
from scipy import integrate, optimize

# Generic example parts of the built-in library (illustrative values, no real datasheet),
# restated as input data in SI units: Ω, 1/K, J, A, V, K/W (R_th,jc = sum of Foster R_i).
PARTS = {
    "example-si-100v": dict(r_25=4.0e-3, alpha=0.007, e_on=60e-6, e_off=40e-6,
                            i_ref=50.0, v_ref=50.0, r_th_jc=0.15 + 0.35),
    "example-sic-1200v": dict(r_25=25e-3, alpha=0.004, e_on=500e-6, e_off=150e-6,
                              i_ref=40.0, v_ref=800.0, r_th_jc=0.10 + 0.25),
    "example-gan-650v": dict(r_25=50e-3, alpha=0.010, e_on=15e-6, e_off=5e-6,
                             i_ref=15.0, v_ref=400.0, r_th_jc=0.20 + 0.40),
}


def _i_l(t: float, period: float, duty: float, i_dc: float, i_pp: float) -> float:
    """Inductor current in A at time t in s within one period (rising during D·T)."""
    t_on = duty * period
    i_valley = i_dc - i_pp / 2.0
    if t < t_on:
        return i_valley + i_pp * t / t_on
    return i_valley + i_pp - i_pp * (t - t_on) / (period - t_on)


def junction_temperature(t_a: float, r_ja: float, p_fixed: float, p_c0: float,
                         alpha: float) -> float:
    """Root of T − T_a − R_th,ja·(P_fixed + P_c0·(1 + α(T − 25))) = 0 in °C.

    Raises ValueError for thermal runaway (loop gain R_th,ja·P_c0·α ≥ 1: no stable solution).
    """
    k = r_ja * p_c0 * alpha
    if k >= 1.0:
        raise ValueError(f"thermal runaway: loop gain R_th·P_c0·alpha = {k:.6g} >= 1")

    def balance(t: float) -> float:
        return t - t_a - r_ja * (p_fixed + p_c0 * (1.0 + alpha * (t - 25.0)))

    if balance(t_a) == 0.0:
        t_j = t_a
    else:
        lo, hi = t_a - 10.0, t_a + 10.0
        while balance(lo) > 0.0:
            lo = t_a - 2.0 * (t_a - lo)
        while balance(hi) < 0.0:
            hi = t_a + 2.0 * (hi - t_a)
        t_j = optimize.brentq(balance, lo, hi, xtol=1e-13, rtol=4 * np.finfo(float).eps)
    closed = (t_a + r_ja * (p_fixed + p_c0 * (1 - 25 * alpha))) / (1 - k)
    assert math.isclose(t_j, closed, rel_tol=1e-12, abs_tol=1e-12), (t_j, closed)
    return t_j


def compute(inp: dict) -> dict:
    """Tool-shaped result of ``buck_losses`` for the given tool input."""
    v_in, v_out = float(inp["v_in"]), float(inp["v_out"])
    i_dc, i_pp = float(inp["i_out"]), float(inp.get("i_ripple", 0.0))
    f_sw, t_a = float(inp["f_sw"]), float(inp.get("t_ambient", 25.0))
    r_ca = float(inp["r_th_case_ambient"])
    hs, ls = PARTS[inp["high_side"]], PARTS[inp["low_side"]]

    duty = v_out / v_in  # volt-second balance of the ideal inductor
    period = 1.0 / f_sw
    t_on = duty * period

    def sq(t: float) -> float:
        return _i_l(t, period, duty, i_dc, i_pp) ** 2

    opts = dict(epsabs=1e-13, epsrel=1e-13, limit=200)
    if i_pp == 0.0:
        i2_hs, i2_ls = duty * i_dc**2, (1 - duty) * i_dc**2  # constant current: exact
    else:
        i2_hs = integrate.quad(sq, 0.0, t_on, **opts)[0] / period
        i2_ls = integrate.quad(sq, t_on, period, **opts)[0] / period
    i2_l = i_dc**2 + i_pp**2 / 12.0
    assert math.isclose(i2_hs, duty * i2_l, rel_tol=1e-11, abs_tol=1e-15)
    assert math.isclose(i2_ls, (1 - duty) * i2_l, rel_tol=1e-11, abs_tol=1e-15)

    i_valley = _i_l(0.0, period, duty, i_dc, i_pp)
    i_peak = i_valley + i_pp

    def e(dev: dict, key: str, i: float) -> float:  # switching energy in J at |i| and V_in
        return dev[key] * abs(i) / dev["i_ref"] * v_in / dev["v_ref"]

    # Event table of the module docstring: which switch commutates against V_in.
    e_hs = (e(hs, "e_off", i_peak) if i_peak > 0 else 0.0) \
        + (e(hs, "e_on", i_valley) if i_valley > 0 else 0.0)
    e_ls = (e(ls, "e_on", i_peak) if i_peak < 0 else 0.0) \
        + (e(ls, "e_off", i_valley) if i_valley < 0 else 0.0)
    p_sw_hs, p_sw_ls = f_sw * e_hs, f_sw * e_ls

    p_c0_hs, p_c0_ls = i2_hs * hs["r_25"], i2_ls * ls["r_25"]
    t_hs = junction_temperature(t_a, hs["r_th_jc"] + r_ca, p_sw_hs, p_c0_hs, hs["alpha"])
    t_ls = junction_temperature(t_a, ls["r_th_jc"] + r_ca, p_sw_ls, p_c0_ls, ls["alpha"])
    p_c_hs = p_c0_hs * (1 + hs["alpha"] * (t_hs - 25.0))
    p_c_ls = p_c0_ls * (1 + ls["alpha"] * (t_ls - 25.0))
    total = p_c_hs + p_sw_hs + p_c_ls + p_sw_ls
    p_out = v_out * i_dc
    return {
        "duty": duty,
        "high_side": {"conduction_w": p_c_hs, "switching_w": p_sw_hs, "t_j_c": t_hs},
        "low_side": {"conduction_w": p_c_ls, "switching_w": p_sw_ls, "t_j_c": t_ls},
        "total_w": total,
        "efficiency_switches_only": p_out / (p_out + total) if p_out + total > 0 else math.nan,
    }
