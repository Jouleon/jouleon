#!/usr/bin/env python3
"""Independent mode-1 oracle of the boost converter (V23-CORE-02), standard library only.

Closed forms of Erickson & Maksimovic, *Fundamentals of Power Electronics*, 3rd ed., ch. 2 and
5, derived here in their own variables (the DCM branch uses K = 2L/(R·T) and the conversion
ratio M = (1 + sqrt(1 + 4·D²/K))/2, not the Rust implementation's D = D_c·sqrt(2·I_L/ΔI)):

- CCM: D = 1 - V_in/V_out, I_L = I_out/(1 - D), I_L,rms² = I_L² + ΔI²/12; Q carries it for D·T,
  the rectifier for (1 - D)·T; rectifier average current I_out.
- DCM (diode rectifier, K < K_crit = D(1 - D)²): D from M, i_pk = V_in·D·T/L, rectifier
  conduction D_2 = D/(M - 1); Q turns on at 0 A (no E_on) and off at i_pk, the diode turns off
  at 0 A (no recovery).
- Switching: linear energy scaling, E_on at the valley and E_off at the peak of Q at V_out; a
  synchronous rectifier switches at zero voltage in CCM; a diode adds E_rec at the valley.

Parts (generic `example-*` values of jouleon-library, written out by hand): example-si-100v
(R_DS(on),25 = 4 mΩ, TC 0.007 1/K, 60/40 µJ at 50 A, 50 V, R_th,jc = 0.15 + 0.35 K/W) and the
diode of example-igbt-1200v (V_F0 = 0.9 V, r_F = 6 mΩ, no TC, E_rec = 4 mJ at 150 A, 600 V
linear, R_th,jc = 0.04 + 0.10 + 0.06 K/W).

``compute(case_input)`` takes the ``evaluate_project`` input and returns the tool's result
shape (analytic mode, per-device thermal paths).
"""

import math

SI = {"r25": 4e-3, "tc": 0.007, "e_on": 60e-6, "e_off": 40e-6, "i_ref": 50.0, "v_ref": 50.0, "r_jc": 0.5}
IGBT_DIODE = {"v_f0": 0.9, "r_f": 6e-3, "e_rec": 4e-3, "i_ref": 150.0, "v_ref": 600.0, "r_jc": 0.2}


def waveform(op, synchronous):
    """Currents of one period: (mode, D, D_rect, valley, peak, rms_q, rms_r, avg_r)."""
    v_in, v_out, i_out, di, f = (op[k] for k in ("v_in", "v_out", "i_out", "i_ripple", "f_sw"))
    d_c = 1.0 - v_in / v_out
    i_l = i_out / (1.0 - d_c)
    if di > 0.0 and not synchronous and i_l < di / 2.0:
        # DCM from K = 2L/(R T) with L fixed by the CCM ripple, then M(D, K).
        l = v_in * d_c / (di * f)
        k = 2.0 * l * f * i_out / v_out
        m = v_out / v_in
        d = math.sqrt(k * m * (m - 1.0))
        i_pk = v_in * d / (l * f)
        d2 = d / (m - 1.0)
        return ("dcm", d, d2, 0.0, i_pk, i_pk * math.sqrt(d / 3.0), i_pk * math.sqrt(d2 / 3.0), 0.5 * i_pk * d2)
    rms2 = i_l * i_l + di * di / 12.0
    return ("ccm", d_c, 1.0 - d_c, i_l - di / 2.0, i_l + di / 2.0,
            math.sqrt(rms2 * d_c), math.sqrt(rms2 * (1.0 - d_c)), (1.0 - d_c) * i_l)


def solve_tj(t_a, r_th, p_const, p_c0_25, tc):
    """T = T_a + R·(p_const + p_c0_25·(1 + tc·(T - 25))), linear in T: closed form."""
    return (t_a + r_th * (p_const + p_c0_25 * (1.0 - 25.0 * tc))) / (1.0 - r_th * p_c0_25 * tc)


def compute(inp):
    project = inp["project"]
    op = project["study"]["operating_point"]
    parts = {p["id"]: p for p in project["parts"]}
    study = project["study"]
    t_a = project["thermal"]["t_ambient"]
    r_ca = {d["part"]: d["r_case_ambient"] for d in project["thermal"]["devices"]}
    diode = parts[study["high_side"]]["kind"] == "diode"
    mode, d, d2, valley, peak, rms_q, rms_r, avg_r = waveform(op, not diode)
    f, v_out = op["f_sw"], op["v_out"]
    q = SI
    # Q: switching at V_out, valley turn-on and peak turn-off (0 A turn-on in DCM).
    sw_q = f * (q["e_on"] * valley + q["e_off"] * peak) / q["i_ref"] * v_out / q["v_ref"]
    pc0_q = rms_q ** 2 * q["r25"]
    tj_q = solve_tj(t_a, r_ca[study["low_side"]] + q["r_jc"], sw_q, pc0_q, q["tc"])
    qres = {"conduction_w": pc0_q * (1 + q["tc"] * (tj_q - 25)), "switching_w": sw_q,
            "reverse_recovery_w": 0.0, "t_j_c": tj_q}
    if diode:
        dd = IGBT_DIODE
        cond = dd["v_f0"] * avg_r + dd["r_f"] * rms_r ** 2
        rec = f * dd["e_rec"] * valley / dd["i_ref"] * v_out / dd["v_ref"]
        tj = t_a + (r_ca[study["high_side"]] + dd["r_jc"]) * (cond + rec)
        rres = {"conduction_w": cond, "switching_w": 0.0, "reverse_recovery_w": rec, "t_j_c": tj}
    else:
        # Synchronous rectifier: ZVS turn-on, hard turn-off only for a negative valley.
        sw_r = f * q["e_off"] * max(-valley, 0.0) / q["i_ref"] * v_out / q["v_ref"]
        pc0_r = rms_r ** 2 * q["r25"]
        tj = solve_tj(t_a, r_ca[study["high_side"]] + q["r_jc"], sw_r, pc0_r, q["tc"])
        rres = {"conduction_w": pc0_r * (1 + q["tc"] * (tj - 25)), "switching_w": sw_r,
                "reverse_recovery_w": 0.0, "t_j_c": tj}
    total = sum(x["conduction_w"] + x["switching_w"] + x["reverse_recovery_w"] for x in (rres, qres))
    p_out = v_out * op["i_out"]
    return {"devices": [rres, qres], "total_loss_w": total, "efficiency": p_out / (p_out + total), "mode": mode}
