#!/usr/bin/env python3
"""Oracle for the flyback reference cases (V23-VER-02, #239; model V23-CORE-05, #237).

Cases: ``topology/flyback-ccm`` (L_lk = 0), ``topology/flyback-dcm`` (L_lk = 0),
``topology/flyback-dcm-rcd-clamp`` (L_lk = 1 µH, RCD clamp at V_cl = 60 V).

Ideal model: n = N_p/N_s, L_m and L_lk referred to the primary, ideal switch and rectifier,
V_out constant; the clamp capacitor holds V_cl, measured from the input rail to the drain (the
drain peaks at V_in + V_cl). Closed forms (Erickson & Maksimović, 3rd ed., ch. 6 and 5):

- CCM: D = n·V_out/(V_in + n·V_out) (M = D/(n·(1 − D))), I_m = I_out/(n·(1 − D)),
  ΔI_m = V_in·D·T/L_m;
- DCM: P_out·T = ½·L_m·I_pk² − ½·L_lk·I_pk²·n·V_out/(V_cl − n·V_out) (the leakage energy and the
  part of the magnetizing energy that flows into the clamp while L_lk resets are lost),
  I_pk = V_in·D·T/(L_m + L_lk); clamp loss P_cl = f·½·L_lk·I_pk²·V_cl/(V_cl − n·V_out);
  with L_lk = 0: M = D/√K, K = 2·L_m/(R·T).

Numerical route: the magnetizing and leakage currents simulated on a fine grid (on-state ramp,
leakage reset into the clamp, secondary conduction while i_m > i_lk), the duty found by
bisection on the simulated average output current, averages and RMS values by quadrature.
Switch currents drain → source, diode currents anode → cathode. NumPy and the standard library
only; never imports Jouleon.
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from v23_common import assert_close, check_cases, load_case, sampled_mean, sampled_rms  # noqa: E402

REL, ABS = 1e-9, 1e-12
N_GRID = 400_000


def bisect(f, lo, hi, it=200):
    flo = f(lo)
    for _ in range(it):
        mid = 0.5 * (lo + hi)
        fm = f(mid)
        if (fm > 0) == (flo > 0):
            lo, flo = mid, fm
        else:
            hi = mid
        if hi - lo < 1e-15:
            break
    return 0.5 * (lo + hi)


def devices(inp):
    sw = inp["switch_device"]
    assert sw["r_ds_on_tc"] == 0.0
    return sw["r_ds_on_25"], inp["rectifier_diode"]


def ccm_closed(inp: dict) -> dict:
    v_in, v_out, i_out, n, l_m, f = (inp[k] for k in ("v_in", "v_out", "i_out", "n", "l_m", "f_sw"))
    assert inp["l_lk"] == 0.0
    t = 1.0 / f
    d = n * v_out / (v_in + n * v_out)
    i_m = i_out / (n * (1 - d))
    di = v_in * d * t / l_m
    i_v, i_pk = i_m - di / 2, i_m + di / 2
    assert i_v > 0, "CCM case must have a positive valley current"
    ms = i_m**2 + di**2 / 12
    r_sw, dio = devices(inp)
    d_avg, d_ms = i_out, n**2 * (1 - d) * ms
    return {
        "duty": d,
        "gain": v_out / v_in,
        # Mean of i_m over the on-time (the tool reports `i_m_on_avg_a`, V23-AI-01): the rising
        # and falling ramps join the same valley and peak, so it equals the period mean I_m.
        "i_m_on_avg_a": (i_v + i_pk) / 2,
        "i_m_valley_a": i_v,
        "i_m_peak_a": i_pk,
        "switch": {
            "i_avg_a": d * i_m,
            "i_rms_a": math.sqrt(d * ms),
            "i_on_a": i_v,
            "i_off_a": i_pk,
            "v_block_v": v_in + n * v_out,
            "conduction_w": d * ms * r_sw,
        },
        "rectifier": {
            "i_avg_a": d_avg,
            "i_rms_a": math.sqrt(d_ms),
            "i_on_a": n * i_pk,
            "i_off_a": n * i_v,
            "v_block_v": v_out + v_in / n,
            "conduction_w": dio["v_f0"] * d_avg + dio["r_f"] * d_ms,
        },
        "clamp_w": 0.0,
    }


def dcm_closed(inp: dict) -> dict:
    v_in, v_out, i_out, n, l_m, l_lk, v_cl, f = (
        inp[k] for k in ("v_in", "v_out", "i_out", "n", "l_m", "l_lk", "v_clamp", "f_sw")
    )
    t = 1.0 / f
    vr = n * v_out
    kappa = l_m - (l_lk * vr / (v_cl - vr) if l_lk > 0 else 0.0)
    i_pk = math.sqrt(2 * v_out * i_out * t / kappa)
    t_on = (l_m + l_lk) * i_pk / v_in
    t_r1 = l_lk * i_pk / (v_cl - vr) if l_lk > 0 else 0.0
    i_m1 = i_pk - vr * t_r1 / l_m
    t_r2 = l_m * i_m1 / vr
    assert t_on + t_r1 + t_r2 < t, "DCM case must end the reset before the period ends"
    d = t_on / t
    s_pk = n * i_m1  # secondary peak current
    d_avg = 0.5 * s_pk * (t_r1 + t_r2) / t
    d_ms = s_pk**2 * (t_r1 + t_r2) / (3 * t)
    r_sw, dio = devices(inp)
    out = {
        "duty": d,
        "gain": v_out / v_in,
        "i_m_peak_a": i_pk,
        "switch": {
            "i_avg_a": 0.5 * i_pk * d,
            "i_rms_a": i_pk * math.sqrt(d / 3),
            "i_on_a": 0.0,
            "i_off_a": i_pk,
            "v_block_v": v_in + (v_cl if l_lk > 0 else vr),
            "conduction_w": i_pk**2 * d / 3 * r_sw,
        },
        "rectifier": {
            "i_avg_a": d_avg,
            "i_rms_a": math.sqrt(d_ms),
            "i_on_a": 0.0 if l_lk > 0 else s_pk,
            "i_off_a": 0.0,
            "v_block_v": v_out + v_in / n,
            "conduction_w": dio["v_f0"] * d_avg + dio["r_f"] * d_ms,
        },
        "clamp_w": f * 0.5 * l_lk * i_pk**2 * v_cl / (v_cl - vr) if l_lk > 0 else 0.0,
        "_p_in": 0.5 * (l_m + l_lk) * i_pk**2 * f,
    }
    if l_lk == 0:
        k = 2 * l_m / ((v_out / i_out) * t)
        out["_k"], out["_k_crit"] = k, n**2 * (1 - d) ** 2
        assert_close("M = D/√K", v_out / v_in, d / math.sqrt(k), 1e-12)
    return out


def simulate(inp: dict) -> dict:
    """Fine-grid simulation; the duty from the simulated average output current."""
    v_in, v_out, i_out, n, l_m, l_lk, v_cl, f = (
        inp[k] for k in ("v_in", "v_out", "i_out", "n", "l_m", "l_lk", "v_clamp", "f_sw")
    )
    t = 1.0 / f
    ts = np.linspace(0.0, t, N_GRID + 1)
    vr = n * v_out

    def waves(d, i_m0=0.0):
        """i_m, i_lk over one period starting at i_m0 (DCM: 0) at the turn-on."""
        t_on = d * t
        on = ts <= t_on
        i_pk = i_m0 + v_in * t_on / (l_m + l_lk)
        im_on = i_m0 + v_in * ts / (l_m + l_lk)
        tau = np.maximum(ts - t_on, 0.0)
        if l_lk > 0:
            i_lk_off = np.maximum(i_pk - (v_cl - vr) / l_lk * tau, 0.0)
        else:
            i_lk_off = np.zeros_like(ts)
        im_off = i_pk - vr / l_m * tau
        if i_m0 == 0.0:
            im_off = np.maximum(im_off, 0.0)
        i_m = np.where(on, im_on, im_off)
        i_lk = np.where(on, im_on, i_lk_off)
        i_sec = np.where(on, 0.0, n * (i_m - i_lk))
        return i_m, i_lk, i_sec

    if inp["l_lk"] == 0.0 and inp.get("_ccm"):
        # CCM: duty from periodicity of i_m, level from the average output current.
        def per(d):
            i_m, _, _ = waves(d, 1.0)
            return i_m[-1] - i_m[0]

        d = bisect(per, 1e-6, 1 - 1e-6)
        _, _, sec1 = waves(d, 0.0 + 1.0)
        # ⟨i_sec⟩ is affine in i_m0 with slope n·(1 − D): solve for I_out.
        _, _, sec0 = waves(d, 2.0)
        a1, a0 = sampled_mean(ts, sec1), sampled_mean(ts, sec0)
        i_m0 = 1.0 + (i_out - a1) * (2.0 - 1.0) / (a0 - a1)
        _, i_lk, i_sec = waves(d, i_m0)
    else:
        d = bisect(lambda d: sampled_mean(ts, waves(d)[2]) - i_out, 1e-4, 0.9)
        _, i_lk, i_sec = waves(d)
    i_sw = np.where(ts <= d * t, i_lk, 0.0)
    p_cl = 0.0
    if l_lk > 0:
        # The leakage reset lasts only ~0.3 % of the period: integrate the clamp current on its
        # own fine grid from the turn-off instant (peak current read from the simulated ramp).
        t_on = d * t
        i_pk = float(np.interp(t_on, ts, np.where(ts <= t_on, i_lk, np.nan), right=np.nan))
        i_pk = v_in * t_on / (l_m + l_lk) if not math.isfinite(i_pk) else i_pk
        t_win = 2.0 * l_lk * i_pk / (v_cl - vr)
        tw = np.linspace(0.0, t_win, 200_001)
        i_cl = np.maximum(i_pk - (v_cl - vr) / l_lk * tw, 0.0)
        p_cl = v_cl * sampled_mean(tw, i_cl) * t_win / t
    return {
        "duty": d,
        "switch": {"i_avg_a": sampled_mean(ts, i_sw), "i_rms_a": sampled_rms(ts, i_sw)},
        "rectifier": {"i_avg_a": sampled_mean(ts, i_sec), "i_rms_a": sampled_rms(ts, i_sec)},
        "clamp_w": p_cl,
    }


def compare_routes(c: dict, s: dict, rel: float) -> None:
    assert_close("duty", s["duty"], c["duty"], rel)
    for side in ("switch", "rectifier"):
        for key, val in s[side].items():
            assert_close(f"{side}/{key}", val, c[side][key], rel, 1e-9)
    assert_close("clamp", s["clamp_w"], c["clamp_w"], rel, 1e-12)


def main() -> int:
    results = {}
    cid = "topology/flyback-ccm"
    inp = load_case(cid)["input"]
    c = ccm_closed(inp)
    # Grid error of the sampled ramps (jump inside one cell): ~1/N.
    compare_routes(c, simulate({**inp, "_ccm": True}), 2e-5)
    assert_close("CCM power", inp["v_in"] * c["switch"]["i_avg_a"], inp["v_out"] * inp["i_out"], 1e-12)
    results[cid] = c
    for cid in ("topology/flyback-dcm", "topology/flyback-dcm-rcd-clamp"):
        inp = load_case(cid)["input"]
        c = dcm_closed(inp)
        compare_routes(c, simulate(inp), 2e-5)
        assert_close("DCM output current", c["rectifier"]["i_avg_a"], inp["i_out"], 1e-12)
        assert_close(
            "DCM power balance",
            c["_p_in"],
            inp["v_out"] * inp["i_out"] + c["clamp_w"],
            1e-12,
        )
        assert_close("input current", inp["v_in"] * c["switch"]["i_avg_a"], c["_p_in"], 1e-12)
        if inp["l_lk"] == 0:
            assert c["_k"] < c["_k_crit"], "DCM needs K < K_crit = n²(1 − D)²"
        results[cid] = c
    return check_cases(results, REL, ABS)


if __name__ == "__main__":
    sys.exit(main())
