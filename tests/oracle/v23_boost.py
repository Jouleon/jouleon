#!/usr/bin/env python3
"""Oracle for the boost reference cases (V23-VER-02, issue #239; model task V23-CORE-02, #234).

Cases: ``topology/boost-ccm-sync``, ``topology/boost-forced-ccm-zvs``, ``topology/boost-dcm-diode-verifier``.
Derivations: the README.md of each case. Two routes per quantity:

1. closed forms (Erickson & Maksimović, *Fundamentals of Power Electronics*, 3rd ed., ch. 2
   (volt-second balance, M = 1/(1 − D)) and ch. 5 (DCM: K = 2L/(R·T), M = (1 + √(1 + 4D²/K))/2));
2. a numerical route: the inductor current is built by integrating v_L/L over a fine time
   grid; the duty and the current level are found by bisection on the steady-state conditions
   (periodicity, average output current) instead of the closed forms, and averages / RMS
   values are trapezoidal quadratures of the sampled switch currents.

Sign convention of the switch results (proposal, see tests/reference/topology/README.md):
MOSFET currents drain → source, diode currents anode → cathode; ZVS turn-on ⇔ i_on ≤ 0 for a
MOSFET. Standard library and NumPy only; never imports Jouleon.
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from v23_common import assert_close, check_cases, load_case, sampled_mean, sampled_rms  # noqa: E402

# Closed-form arithmetic on both sides: agreement to rounding (1e-9 rel, 1e-12 abs).
REL, ABS = 1e-9, 1e-12
N_GRID = 1_000_000  # samples per period for the numerical route


def bisect(f, lo, hi, tol=1e-15, it=200):
    """Root of a monotonic f on [lo, hi] by bisection."""
    flo = f(lo)
    for _ in range(it):
        mid = 0.5 * (lo + hi)
        fm = f(mid)
        if (fm > 0) == (flo > 0):
            lo, flo = mid, fm
        else:
            hi = mid
        if hi - lo < tol * max(1.0, abs(hi)):
            break
    return 0.5 * (lo + hi)


def mosfet_r(dev: dict) -> float:
    """R_DS(on) in Ω at the case's T_j (r_ds_on_tc = 0 in every case, so T_j does not matter)."""
    assert dev["r_ds_on_tc"] == 0.0
    return dev["r_ds_on_25"]


# ---------------------------------------------------------------------------------------------
# CCM (synchronous: the current may be negative; forced CCM)
# ---------------------------------------------------------------------------------------------


def ccm_closed(inp: dict) -> dict:
    v_in, v_out, i_out, di = (inp[k] for k in ("v_in", "v_out", "i_out", "i_ripple"))
    d = 1.0 - v_in / v_out
    i_l = i_out / (1.0 - d)
    i_v, i_p = i_l - di / 2, i_l + di / 2
    ms = i_l**2 + di**2 / 12.0  # mean square of the triangle over any of its ramps
    r_ls = mosfet_r(inp["low_side_device"])
    r_hs = mosfet_r(inp["high_side_device"])
    return {
        "duty": d,
        "i_l_avg_a": i_l,
        "i_l_valley_a": i_v,
        "i_l_peak_a": i_p,
        "low_side": {
            "i_avg_a": d * i_l,
            "i_rms_a": math.sqrt(d * ms),
            "i_on_a": i_v,
            "i_off_a": i_p,
            "v_block_v": v_out,
            "conduction_w": d * ms * r_ls,
        },
        # Synchronous rectifier: drain at the output, so the forward inductor current flows
        # source → drain (negative in the drain → source convention).
        "high_side": {
            "i_avg_a": -(1.0 - d) * i_l,
            "i_rms_a": math.sqrt((1.0 - d) * ms),
            "i_on_a": -i_p,
            "i_off_a": -i_v,
            "v_block_v": v_out,
            "conduction_w": (1.0 - d) * ms * r_hs,
        },
        "p_out_w": v_out * i_out,
    }


def ccm_numeric(inp: dict) -> dict:
    """Simulated inductor current of the synchronous boost (both switches conduct both ways)."""
    v_in, v_out, i_out, di, f = (inp[k] for k in ("v_in", "v_out", "i_out", "i_ripple", "f_sw"))
    t_sw = 1.0 / f
    ts = np.linspace(0.0, t_sw, N_GRID + 1)

    def wave(d, l, i0):
        on = ts < d * t_sw
        # Integral of the piecewise-constant v_L over each grid cell [a, b], with the switching
        # instant d·T placed exactly inside its cell, accumulated from i0.
        a, b, tb = ts[:-1], ts[1:], d * t_sw
        t_on = np.clip(np.minimum(b, tb) - a, 0.0, b - a)
        inc = (v_in * t_on + (v_in - v_out) * ((b - a) - t_on)) / l
        i = np.concatenate(([i0], i0 + np.cumsum(inc)))
        return i, on

    # 1) Duty from periodicity of the simulated current, i(T) = i(0) (L and i0 do not matter).
    def end_minus_start(d):
        i, _ = wave(d, 1.0, 0.0)
        return i[-1] - i[0]

    d = bisect(end_minus_start, 1e-9, 1 - 1e-9)
    # 2) L from the peak-to-peak ripple of the simulated current, i0 from ⟨i_HS⟩ = I_out.
    i_test, _ = wave(d, 1.0, 0.0)
    l = (i_test.max() - i_test.min()) / di
    i_shape, on = wave(d, l, 0.0)
    off_mean = sampled_mean(ts, np.where(on, 0.0, i_shape))
    i0 = (i_out - off_mean) / (1.0 - d)  # ⟨i·1_off⟩ = (1 − D)·i0 + ⟨shape·1_off⟩
    i_l = i_shape + i0
    i_ls = np.where(on, i_l, 0.0)
    i_hs = np.where(on, 0.0, -i_l)
    k_on_end = int(np.searchsorted(ts, d * t_sw)) - 1
    return {
        "duty": d,
        "i_l_avg_a": sampled_mean(ts, i_l),
        "i_l_valley_a": float(i_l.min()),
        "i_l_peak_a": float(i_l.max()),
        "low_side": {
            "i_avg_a": sampled_mean(ts, i_ls),
            "i_rms_a": sampled_rms(ts, i_ls),
            "i_on_a": float(i_l[0]),
            "i_off_a": float(i_l[k_on_end]),
        },
        "high_side": {
            "i_avg_a": sampled_mean(ts, i_hs),
            "i_rms_a": sampled_rms(ts, i_hs),
        },
    }


# ---------------------------------------------------------------------------------------------
# DCM (asynchronous: boost diode, the inductor current stops at zero)
# ---------------------------------------------------------------------------------------------


def dcm_closed(inp: dict) -> dict:
    v_in, v_out, i_out, l, f = (inp[k] for k in ("v_in", "v_out", "i_out", "l", "f_sw"))
    t_sw = 1.0 / f
    r = v_out / i_out
    k = 2.0 * l / (r * t_sw)  # Erickson ch. 5
    m = v_out / v_in
    d = math.sqrt(k * m * (m - 1.0))  # from M = (1 + √(1 + 4D²/K))/2
    k_crit = (1.0 - v_in / v_out) * (v_in / v_out) ** 2  # D(1 − D)² at the CCM duty
    i_pk = v_in * d * t_sw / l
    d2 = i_pk * l / ((v_out - v_in) * t_sw)
    r_ls = mosfet_r(inp["low_side_device"])
    dio = inp["high_side_diode"]
    ms_ls = i_pk**2 * d / 3.0
    ms_d = i_pk**2 * d2 / 3.0
    return {
        "duty": d,
        "duty_diode": d2,
        "k": k,
        "k_crit": k_crit,
        "i_l_peak_a": i_pk,
        "i_in_avg_a": 0.5 * i_pk * (d + d2),
        "low_side": {
            "i_avg_a": 0.5 * i_pk * d,
            "i_rms_a": math.sqrt(ms_ls),
            "i_on_a": 0.0,
            "i_off_a": i_pk,
            "conduction_w": ms_ls * r_ls,
        },
        "high_side": {
            "i_avg_a": 0.5 * i_pk * d2,
            "i_rms_a": math.sqrt(ms_d),
            "i_on_a": i_pk,
            "i_off_a": 0.0,
            "conduction_w": dio["v_f0"] * 0.5 * i_pk * d2 + dio["r_f"] * ms_d,
        },
        "p_out_w": v_out * i_out,
    }


def dcm_numeric(inp: dict) -> dict:
    """Simulated DCM current: ramp up during D·T, ramp down while > 0, then zero."""
    v_in, v_out, i_out, l, f = (inp[k] for k in ("v_in", "v_out", "i_out", "l", "f_sw"))
    t_sw = 1.0 / f
    ts = np.linspace(0.0, t_sw, N_GRID + 1)

    def currents(d):
        t_on = d * t_sw
        i_pk = v_in * t_on / l
        fall = (v_out - v_in) / l
        i = np.where(ts <= t_on, v_in * ts / l, np.maximum(i_pk - fall * (ts - t_on), 0.0))
        i_sw = np.where(ts <= t_on, i, 0.0)
        i_d = np.where(ts > t_on, i, 0.0)
        return i, i_sw, i_d

    d = bisect(lambda d: sampled_mean(ts, currents(d)[2]) - i_out, 1e-6, 0.9, tol=1e-13)
    i, i_sw, i_d = currents(d)
    return {
        "duty": d,
        "i_l_peak_a": float(i.max()),
        "low_side": {"i_avg_a": sampled_mean(ts, i_sw), "i_rms_a": sampled_rms(ts, i_sw)},
        "high_side": {"i_avg_a": sampled_mean(ts, i_d), "i_rms_a": sampled_rms(ts, i_d)},
    }


def self_check(closed: dict, numeric: dict, rel: float) -> None:
    """Both routes agree; the tolerance is the quadrature / grid error of the numerical route."""
    for key in ("duty", "i_l_peak_a"):
        assert_close(key, numeric[key], closed[key], rel)
    for side in ("low_side", "high_side"):
        for key, val in numeric[side].items():
            assert_close(f"{side}/{key}", val, closed[side][key], rel, 1e-9)


def main() -> int:
    results = {}
    for cid in ("topology/boost-ccm-sync", "topology/boost-forced-ccm-zvs"):
        inp = load_case(cid)["input"]
        c = ccm_closed(inp)
        # Grid error of the numerical route: a jump of the switch current inside one trapezoid
        # cell and the sampled ripple extremes (used for L) are each off by O(1/N) of the
        # value; with N = 1e6 and jump/mean ≤ 4 this is ≤ 1e-5, so 5e-5 leaves margin while
        # still catching any formula error of the size of a ripple term (ΔI²/(12·I²) ≥ 3e-3).
        self_check(c, ccm_numeric(inp), 5e-5)
        assert_close("CCM: power balance", inp["v_in"] * c["i_l_avg_a"], c["p_out_w"], 1e-12)
        results[cid] = c
    cid = "topology/boost-dcm-diode-verifier"
    inp = load_case(cid)["input"]
    c = dcm_closed(inp)
    self_check(c, dcm_numeric(inp), 5e-5)
    assert c["k"] < c["k_crit"], "the DCM case must satisfy K < K_crit"
    assert_close("DCM: power balance", inp["v_in"] * c["i_in_avg_a"], c["p_out_w"], 1e-12)
    assert_close("DCM: diode current = I_out", c["high_side"]["i_avg_a"], inp["i_out"], 1e-12)
    results[cid] = c
    return check_cases(results, REL, ABS)


if __name__ == "__main__":
    sys.exit(main())
