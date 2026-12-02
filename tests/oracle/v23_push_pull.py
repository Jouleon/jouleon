#!/usr/bin/env python3
"""Oracle for the push-pull reference cases (V23-VER-02, #239; model V23-CORE-05, #237).

Cases: ``topology/push-pull-diode`` (template defaults, diode rectifier) and
``topology/push-pull-sync`` (synchronous rectifier, low duty).

Ideal model: centre-tapped primary and secondary, n = N_p/N_s of one primary half over one
secondary half, L_m = ∞, no leakage, output inductor L_o (set by the given ripple), V_out
constant. Each switch is on for D·T per period T = 1/f_sw (0 ≤ D ≤ ½), the switches alternate,
so the output inductor sees V_in/n − V_out for D·T and −V_out for (½ − D)·T, twice per period
(ripple frequency 2·f_sw). Volt-second balance: V_out = 2·D·V_in/n (Erickson & Maksimović,
3rd ed., ch. 6: M = 2·n_E·D with n_E = N_s/N_p). While both switches are off, the two
secondary halves share the output current equally (ampere-turn balance with zero primary
current). Blocking voltages 2·V_in (switch) and 2·V_in/n (rectifier).

Numerical route: the output inductor current simulated on a fine grid, the duty from its
periodicity by bisection, the level from the average output current, the switch and rectifier
currents assembled from the switching pattern and integrated numerically.
Switch currents drain → source, diode currents anode → cathode (a synchronous rectifier
carries negative drain → source current). NumPy and the standard library only.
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
CASES = ("topology/push-pull-diode", "topology/push-pull-sync")


def closed(inp: dict) -> dict:
    v_in, v_out, i_out, n, di = (inp[k] for k in ("v_in", "v_out", "i_out", "n", "i_ripple"))
    d = n * v_out / (2 * v_in)
    i_v, i_pk = i_out - di / 2, i_out + di / 2
    ms = i_out**2 + di**2 / 12
    sw = inp["switches_device"]
    assert sw["r_ds_on_tc"] == 0.0
    switch = {
        "i_avg_a": d * i_out / n,
        "i_rms_a": math.sqrt(d * ms) / n,
        "i_on_a": i_v / n,
        "i_off_a": i_pk / n,
        "v_block_v": 2 * v_in,
        "conduction_w": d * ms / n**2 * sw["r_ds_on_25"],
    }
    r_ms = ms * (d / 2 + 0.25)
    if "rectifier_diode" in inp:
        dio = inp["rectifier_diode"]
        rect = {
            "i_avg_a": i_out / 2,
            "i_rms_a": math.sqrt(r_ms),
            "i_on_a": i_pk / 2,
            "i_off_a": i_v / 2,
            "v_block_v": 2 * v_in / n,
            "conduction_w": dio["v_f0"] * i_out / 2 + dio["r_f"] * r_ms,
        }
    else:
        sr = inp["rectifier_device"]
        assert sr["r_ds_on_tc"] == 0.0
        rect = {
            "i_avg_a": -i_out / 2,
            "i_rms_a": math.sqrt(r_ms),
            "i_on_a": -i_pk / 2,
            "i_off_a": -i_v / 2,
            "v_block_v": 2 * v_in / n,
            "conduction_w": r_ms * sr["r_ds_on_25"],
        }
    return {
        "duty": d,
        "gain": v_out / v_in,
        "i_in_avg_a": 2 * d * i_out / n,
        "switches": {"a": switch, "b": dict(switch)},
        "rectifier": {"a": rect, "b": dict(rect)},
    }


def numeric(inp: dict) -> dict:
    v_in, v_out, i_out, n, di, f = (inp[k] for k in ("v_in", "v_out", "i_out", "n", "i_ripple", "f_sw"))
    t = 1.0 / f
    ts = np.linspace(0.0, t, N_GRID + 1)

    def pattern(d):
        ph = np.mod(ts, t)
        a_on = ph < d * t
        b_on = (ph >= t / 2) & (ph < t / 2 + d * t)
        return a_on, b_on

    def inductor(d, l, i0):
        a_on, b_on = pattern(d)
        a_, b_ = ts[:-1], ts[1:]

        def overlap(t0, t1):
            return np.clip(np.minimum(b_, t1) - np.maximum(a_, t0), 0.0, None)

        on_time = overlap(0.0, d * t) + overlap(t / 2, t / 2 + d * t)
        inc = ((v_in / n) * on_time - v_out * (b_ - a_)) / l
        return np.concatenate(([i0], i0 + np.cumsum(inc))), a_on, b_on

    def per(d):
        i, _, _ = inductor(d, 1.0, 0.0)
        return i[-1] - i[0]

    lo, hi = 1e-9, 0.5
    flo = per(lo)
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        fm = per(mid)
        if (fm > 0) == (flo > 0):
            lo, flo = mid, fm
        else:
            hi = mid
    d = 0.5 * (lo + hi)
    shape, _, _ = inductor(d, 1.0, 0.0)
    l = (shape.max() - shape.min()) / di
    shape, a_on, b_on = inductor(d, l, 0.0)
    i_lo = shape + (i_out - sampled_mean(ts, shape))
    off = ~(a_on | b_on)
    i_sw_a = np.where(a_on, i_lo / n, 0.0)
    i_rect_a = np.where(a_on, i_lo, np.where(off, i_lo / 2, 0.0))
    return {
        "duty": d,
        "switches": {"a": {"i_avg_a": sampled_mean(ts, i_sw_a), "i_rms_a": sampled_rms(ts, i_sw_a)}},
        "rectifier": {"a": {"i_avg_a": sampled_mean(ts, i_rect_a), "i_rms_a": sampled_rms(ts, i_rect_a)}},
    }


def main() -> int:
    results = {}
    for cid in CASES:
        inp = load_case(cid)["input"]
        c = closed(inp)
        s = numeric(inp)
        assert_close("duty", s["duty"], c["duty"], 1e-9)
        assert_close("switch avg", s["switches"]["a"]["i_avg_a"], c["switches"]["a"]["i_avg_a"], 2e-5)
        assert_close("switch rms", s["switches"]["a"]["i_rms_a"], c["switches"]["a"]["i_rms_a"], 2e-5)
        assert_close("rect avg", s["rectifier"]["a"]["i_avg_a"], abs(c["rectifier"]["a"]["i_avg_a"]), 2e-5)
        assert_close("rect rms", s["rectifier"]["a"]["i_rms_a"], c["rectifier"]["a"]["i_rms_a"], 2e-5)
        assert_close("power", inp["v_in"] * c["i_in_avg_a"], inp["v_out"] * inp["i_out"], 1e-12)
        results[cid] = c
    return check_cases(results, REL, ABS)


if __name__ == "__main__":
    sys.exit(main())
