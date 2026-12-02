#!/usr/bin/env python3
"""Oracle for the CLLC and bidirectional CLL (LLC) reference cases (V23-VER-02, #239; model
V23-CORE-06, #238).

Cases:

- ``topology/bidirectional-cll-fha`` (FHA, simulation mode 1) and
  ``topology/bidirectional-cll-time-domain`` (exact ideal circuit, mode 3), both at
  V_dc = 450 V, V_bat = 30 V, 150 kHz with the tank of Hillers, Christen, Biela, EPE-PEMC 2012
  (n = 12.5, L_s = L_p = 172 µH, C_s = 7.5 nF);
- ``topology/bidirectional-cll-time-domain-po`` (exact, mode 3): V_bat = 48 V, 127 kHz, below
  resonance with a rectifier blocking interval (PO mode); FHA has no solution there;
- ``topology/cllc-fha`` and ``topology/cllc-time-domain``: the CLLC template tank
  (n = 1, L_r1 = L_r2 = 30 µH, C_r1 = C_r2 = 37.5 nF, L_m = 150 µH) at 400 V → 380 V, 162 kHz;
- ``topology/cllc-fha-n2``: n = 2 with the secondary tank on the secondary side
  (L_r2 = 7.5 µH, C_r2 = 150 nF), 400 V → 190 V: referred, the same tank and voltages as
  ``cllc-fha``, so the same power (checked) and doubled secondary currents.

Routes: FHA closed forms; the exact model by event-driven matrix-exponential integration and
Newton shooting (``v23_resonant_lib``), checked here by (a) the power balance P_in = P_out of the
lossless circuit, (b) an independent fixed-step RK4 integration of the circuit equations over
one half period from the shooting state (must return −x(0)), (c) the CLLC model with a
vanishing secondary tank against the CLL model. Standard library and NumPy only.
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from v23_common import assert_close, check_cases, load_case  # noqa: E402
from v23_resonant_lib import Cll, Cllc, fha_cll, fha_cllc  # noqa: E402

# FHA values: closed form plus a 1D root (CLLC) solved to 1e-15: compare at 1e-9.
# Exact values: shooting residual < 1e-12 of the state scale, Simpson quadrature with 4000
# intervals per piece (error < 1e-12); compare at 1e-9.
REL, ABS = 1e-9, 1e-9


def startup(model, n_states, n_half=600):
    """Start-up from rest (bridge alternating) as the initial guess of the shooting."""
    x = np.zeros(n_states)
    mode = 0
    for k in range(n_half):
        x, mode, _ = model.sim.half_period(x, mode, +1 if k % 2 == 0 else -1)
    return x


def rk4_half_period_cll(m: Cll, x0, steps=200_000):
    """Fixed-step RK4 of the CLL circuit equations with the rectifier decided per step from
    the sign of its current (blocking while |v_Lp| < n·V_out): an integrator independent of the
    matrix-exponential / event-location solver."""
    h = 0.5 / m.f / steps
    x = np.array(x0, dtype=float)

    def deriv(x, r):
        v = m.v_in
        if r == 0:
            di = (v - x[1]) / (m.l_s + m.l_p)
            return np.array([di, x[0] / m.c_s, di])
        return np.array([(v - x[1] - r * m.vo_ref) / m.l_s, x[0] / m.c_s, r * m.vo_ref / m.l_p])

    r = m.next_mode(None, +1, x)
    for _ in range(steps):
        k1 = deriv(x, r)
        k2 = deriv(x + h / 2 * k1, r)
        k3 = deriv(x + h / 2 * k2, r)
        k4 = deriv(x + h * k3, r)
        xn = x + h / 6 * (k1 + 2 * k2 + 2 * k3 + k4)
        # Mode change inside the step: redo the step in two parts at the linearly located event.
        if r != 0 and r * (xn[0] - xn[2]) < 0:
            g0, g1 = r * (x[0] - x[2]), r * (xn[0] - xn[2])
            tau = h * g0 / (g0 - g1)
            for hh in (tau,):
                k1 = deriv(x, r)
                k2 = deriv(x + hh / 2 * k1, r)
                k3 = deriv(x + hh / 2 * k2, r)
                k4 = deriv(x + hh * k3, r)
                x = x + hh / 6 * (k1 + 2 * k2 + 2 * k3 + k4)
            x[2] = x[0]  # rectifier current exactly zero at the event
            r = m.next_mode(r, +1, x)
            hh = h - tau
            k1 = deriv(x, r)
            k2 = deriv(x + hh / 2 * k1, r)
            k3 = deriv(x + hh / 2 * k2, r)
            k4 = deriv(x + hh * k3, r)
            x = x + hh / 6 * (k1 + 2 * k2 + 2 * k3 + k4)
            continue
        if r == 0:
            v_m = m.v_m_blocking(+1, xn)
            if abs(v_m) >= m.vo_ref:
                v0 = m.v_m_blocking(+1, x)
                target = math.copysign(m.vo_ref, v_m)
                tau = h * (target - v0) / (v_m - v0)
                k1 = deriv(x, 0)
                k2 = deriv(x + tau / 2 * k1, 0)
                k3 = deriv(x + tau / 2 * k2, 0)
                k4 = deriv(x + tau * k3, 0)
                x = x + tau / 6 * (k1 + 2 * k2 + 2 * k3 + k4)
                r = 1 if v_m > 0 else -1
                hh = h - tau
                k1 = deriv(x, r)
                k2 = deriv(x + hh / 2 * k1, r)
                k3 = deriv(x + hh / 2 * k2, r)
                k4 = deriv(x + hh * k3, r)
                x = x + hh / 6 * (k1 + 2 * k2 + 2 * k3 + k4)
                continue
        x = xn
    return x


def cll_result(fha_or_exact: dict, inp: dict, kind: str) -> dict:
    """Tool-shaped result (proposal, tests/reference/topology/README.md)."""
    n = inp["n"]
    r1 = inp["primary_device"]["r_ds_on_25"]
    r2 = inp["secondary_device"]["r_ds_on_25"]
    tank = fha_or_exact["tank_rms_a"]
    if kind == "fha":
        sec = n * fha_or_exact["rectifier_ac_rms_a"]
    else:
        sec = fha_or_exact["secondary_rms_a"]
    return {
        "p_out_w": fha_or_exact["p_out_w"],
        "i_out_a": fha_or_exact["i_out_a"],
        "i_in_avg_a": fha_or_exact["i_in_avg_a"],
        "tank_rms_a": tank,
        "magnetizing_rms_a": fha_or_exact["magnetizing_rms_a"],
        "transformer_secondary_rms_a": sec,
        "f_r_hz": 1.0 / (2 * math.pi * math.sqrt(inp["l_s"] * inp["c_s"])),
        "primary": {
            "a_upper": {
                "i_rms_a": tank / math.sqrt(2),
                "i_on_a": fha_or_exact["i_switch_a"],
                "conduction_w": tank**2 / 2 * r1,
            }
        },
        "secondary": {"a_upper": {"i_rms_a": sec / math.sqrt(2), "conduction_w": sec**2 / 2 * r2}},
    }


def cllc_result(d: dict, inp: dict) -> dict:
    r1 = inp["primary_device"]["r_ds_on_25"]
    r2 = inp["secondary_device"]["r_ds_on_25"]
    t1, t2 = d["primary_tank_rms_a"], d["secondary_tank_rms_a"]
    return {
        "p_out_w": d["p_out_w"],
        "i_out_a": d["i_out_a"],
        "i_in_avg_a": d["i_in_avg_a"],
        "primary_tank_rms_a": t1,
        "secondary_tank_rms_a": t2,
        "magnetizing_rms_a": d["magnetizing_rms_a"],
        "f_r_hz": 1.0 / (2 * math.pi * math.sqrt(inp["l_r1"] * inp["c_r1"])),
        "primary": {
            "a_upper": {"i_rms_a": t1 / math.sqrt(2), "i_on_a": d["i_switch_a"], "conduction_w": t1**2 / 2 * r1}
        },
        "secondary": {"a_upper": {"i_rms_a": t2 / math.sqrt(2), "conduction_w": t2**2 / 2 * r2}},
    }


def cll_args(inp):
    return tuple(inp[k] for k in ("v_in", "v_out", "n", "l_s", "c_s", "l_p", "f_sw"))


def cllc_args(inp):
    return tuple(inp[k] for k in ("v_in", "v_out", "n", "l_r1", "c_r1", "l_r2", "c_r2", "l_m", "f_sw"))


def exact_cll(inp):
    m = Cll(*cll_args(inp))
    s = m.steady_state(startup(m, 3))
    assert s["residual"] < 1e-9, s["residual"]
    assert_close("CLL power balance", s["p_in_w"], s["p_out_w"], 1e-10)
    x_rk = rk4_half_period_cll(m, s["x0"])
    # RK4 at T/4e5 per step: global error ~1e-10 of the state; event placement by linear
    # interpolation inside one step adds O(h²); require agreement to 1e-6 of the state scale.
    scale = np.max(np.abs(s["x0"]))
    for j in range(3):
        assert_close(f"RK4 state {j}", x_rk[j], -s["x0"][j], 0.0, 1e-6 * scale)
    return s


def main() -> int:
    results = {}
    # CLL, FHA and exact at the same point.
    inp = load_case("topology/bidirectional-cll-fha")["input"]
    f = fha_cll(*cll_args(inp))
    assert_close("FHA input amplitude", f["check_v_in_ac"], 1.0, 1e-12)
    results["topology/bidirectional-cll-fha"] = cll_result(f, inp, "fha")
    # Cross-model check: CLLC FHA with a vanishing secondary tank equals the CLL FHA.
    g = fha_cllc(inp["v_in"], inp["v_out"], inp["n"], inp["l_s"], inp["c_s"], 1e-15, 1e3, inp["l_p"], inp["f_sw"])
    assert_close("CLLC→CLL FHA power", g["p_out_w"], f["p_out_w"], 1e-6)

    for cid in ("topology/bidirectional-cll-time-domain", "topology/bidirectional-cll-time-domain-po"):
        inp = load_case(cid)["input"]
        results[cid] = cll_result(exact_cll(inp), inp, "exact")

    inp = load_case("topology/cllc-fha")["input"]
    f = fha_cllc(*cllc_args(inp))
    assert_close("CLLC FHA input amplitude", f["check_v_in_ac"], 1.0, 1e-12)
    results["topology/cllc-fha"] = cllc_result(f, inp)

    # n = 2 with the secondary tank given on the secondary side: referred, it is the tank of
    # cllc-fha at the same referred voltage, so the power must be the same.
    p_n1 = f["p_out_w"]
    inp = load_case("topology/cllc-fha-n2")["input"]
    f = fha_cllc(*cllc_args(inp))
    assert_close("CLLC FHA (n = 2) input amplitude", f["check_v_in_ac"], 1.0, 1e-12)
    assert_close("CLLC FHA power, n = 2 vs n = 1", f["p_out_w"], p_n1, 1e-12)
    results["topology/cllc-fha-n2"] = cllc_result(f, inp)

    inp = load_case("topology/cllc-time-domain")["input"]
    m = Cllc(*cllc_args(inp))
    s = m.steady_state(startup(m, 4))
    assert s["residual"] < 1e-9, s["residual"]
    assert_close("CLLC power balance", s["p_in_w"], s["p_out_w"], 1e-10)
    results["topology/cllc-time-domain"] = cllc_result(s, inp)
    # Cross-model check of the exact solvers: CLLC with a tiny secondary tank (L_r2 → 0,
    # C_r2 → ∞) against the CLL at the CLL time-domain point.
    inp_c = load_case("topology/bidirectional-cll-time-domain")["input"]
    a = cll_args(inp_c)
    s_cll = exact_cll(inp_c)
    m2 = Cllc(a[0], a[1], a[2], a[3], a[4], 1e-13, 100.0, a[5], a[6])
    s2 = m2.steady_state([s_cll["x0"][0], s_cll["x0"][1], s_cll["x0"][0] - s_cll["x0"][2], 0.0])
    # C_r2 = 100 F (referred 0.64 F) leaves a ripple of ~1e-6 of n·V_out on it; with
    # (f/P)·dP/df ≈ −46 the powers agree to ~1e-4.
    assert_close("CLLC(tiny tank) vs CLL power", s2["p_out_w"], s_cll["p_out_w"], 1e-4)
    return check_cases(results, REL, ABS)


if __name__ == "__main__":
    sys.exit(main())
