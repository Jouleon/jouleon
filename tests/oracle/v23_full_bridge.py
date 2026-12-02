#!/usr/bin/env python3
"""Oracle for the phase-shifted full-bridge reference cases (V23-VER-02, #239; model V23-CORE-04, #236).

Cases: ``topology/full-bridge-psfb-no-leakage`` (L_lk → 0⁺) and
``topology/full-bridge-psfb-duty-loss`` (L_lk = 5 µH).

Ideal model (the circuit of the template with ideal parts; Mohan, Undeland, Robbins, *Power
Electronics*, 3rd ed., ch. 10 for the full-bridge converter, phase-shift operation as in
Sabate, Vlatkovic, Ridley, Lee, Cho, APEC 1990): primary bridge with phase shift, no dead time
and no C_oss (instant transitions), leakage L_lk referred to the primary, L_m = ∞, ideal
full-bridge diode rectifier, output inductor L_o (set by the given peak-to-peak ripple), V_out
constant. Per half period T/2, from the lagging-leg transition at t = 0:

- commutation [0, t_c]: v_ab = +V_in, all four diodes conduct (rectifier output 0), i_p rises
  at V_in/L_lk from −i_o(0)/n to +i_o(t_c)/n, i_o falls at V_out/L_o;
- active [t_c, t_a]: one diode pair, i_p = i_o/n, di_o/dt = (V_in/n − V_out)/(L_o + L_lk/n²);
- freewheeling [t_a, T/2] (both lower or both upper switches on, v_ab = 0): the same pair keeps
  conducting, i_p = i_o/n, di_o/dt = −V_out/(L_o + L_lk/n²) (the primary current circulates).

Routes: (1) the interval equations above solved by Newton (unknowns i_o(0), t_c, t_a, L_o; the
average output current and the ripple given); (2) a brute-force simulation that only knows the
circuit (bridge voltage pattern, KVL, diode conduction rules: all four diodes while
|n·i_p| < i_o, one pair while its rectified voltage is ≥ 0), with the duty and L_o of route 1;
it must reproduce I_out, ΔI and the currents. n = N_p/N_s. Switch currents drain → source,
diode currents anode → cathode. NumPy and the standard library only; never imports Jouleon.
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from v23_common import assert_close, check_cases, load_case, pwl_mean, pwl_rms  # noqa: E402

REL, ABS = 1e-9, 1e-12
CASES = ("topology/full-bridge-psfb-no-leakage", "topology/full-bridge-psfb-duty-loss")


def intervals(v_in, v_out, n, l_lk, f, i0, t_c, t_a, l_o):
    """Breakpoint currents of the output inductor for given interval times."""
    t_h = 0.5 / f
    l_eff = l_o + l_lk / n**2
    i_v = i0 - v_out * t_c / l_o
    i_pk = i_v + (v_in / n - v_out) / l_eff * (t_a - t_c)
    i_end = i_pk - v_out / l_eff * (t_h - t_a)
    return t_h, i_v, i_pk, i_end


def solve(inp: dict):
    v_in, v_out, i_out, n, l_lk, di, f = (
        inp[k] for k in ("v_in", "v_out", "i_out", "n", "l_lk", "i_ripple", "f_sw")
    )
    t_h = 0.5 / f
    # Start: first-order values (duty loss 4·f·L_lk·I_out/(n·V_in), D_eff = n·V_out/V_in).
    d_eff = n * v_out / v_in
    l_o0 = (v_in / n - v_out) * d_eff * t_h / di
    t_c0 = l_lk * 2 * i_out / (n * v_in)
    x = np.array([i_out - di / 2 + v_out * t_c0 / l_o0, t_c0, d_eff * t_h + t_c0, l_o0])
    scale = np.array([i_out, t_h, t_h, l_o0])

    def resid(z):
        i0, t_c, t_a, l_o = z
        _, i_v, i_pk, i_end = intervals(v_in, v_out, n, l_lk, f, i0, t_c, t_a, l_o)
        avg = pwl_mean([0, t_c, t_a, t_h], [i0, i_v, i_pk, i_end])
        return np.array(
            [
                (t_c - l_lk * (i0 + i_v) / (n * v_in)) / t_h,
                (i_end - i0) / i_out,
                (avg - i_out) / i_out,
                (i_pk - i_v - di) / i_out,
            ]
        )

    for _ in range(50):
        r = resid(x)
        if np.max(np.abs(r)) < 1e-15:
            break
        jac = np.zeros((4, 4))
        for j in range(4):
            h = 1e-7 * scale[j]
            xp, xm = x.copy(), x.copy()
            xp[j] += h
            xm[j] -= h
            jac[:, j] = (resid(xp) - resid(xm)) / (2 * h)
        x = x - np.linalg.solve(jac, r)
    i0, t_c, t_a, l_o = x
    t_h, i_v, i_pk, _ = intervals(v_in, v_out, n, l_lk, f, i0, t_c, t_a, l_o)
    return i0, i_v, i_pk, t_c, t_a, l_o, t_h


def closed(inp: dict) -> dict:
    n, l_lk = inp["n"], inp["l_lk"]
    i0, i_v, i_pk, t_c, t_a, l_o, t_h = solve(inp)
    tp = [0.0, t_c, t_a, t_h]
    ip = [-i0 / n, i_v / n, i_pk / n, i0 / n]  # primary current over the positive half
    i_p_rms = pwl_rms(tp, ip)
    # Input current: the source delivers i_p while v_ab = +V_in, i.e. on [0, t_a].
    i_in = pwl_mean([0.0, t_c, t_a], [-i0 / n, i_v / n, i_pk / n]) * t_a / t_h
    # Diode D1 (pair 1, conducts the positive half) over one full period.
    td = [0.0, t_c, t_a, t_h, t_h + t_c, 2 * t_h]
    idd = [0.0, i_v, i_pk, i0, 0.0, 0.0]
    d_avg, d_rms = pwl_mean(td, idd), pwl_rms(td, idd)
    # Signed averages of a leading-leg and a lagging-leg switch over one period.
    lead_window = pwl_mean([0.0, t_h - t_a, t_h - t_a + t_c, t_h], [-i_pk / n, -i0 / n, i_v / n, i_pk / n]) / 2
    lag_window = pwl_mean(tp, ip) / 2
    r_p = inp["primary_device"]["r_ds_on_25"]
    assert inp["primary_device"]["r_ds_on_tc"] == 0.0
    dio = inp["rectifier_diode"]

    def switch(i_on, i_off, avg):
        return {
            "i_rms_a": i_p_rms / math.sqrt(2),
            "i_avg_a": avg,
            "i_on_a": i_on,
            "i_off_a": i_off,
            "conduction_w": i_p_rms**2 / 2 * r_p,
        }

    lead = switch(-i_pk / n, i_pk / n, lead_window)
    lag = switch(-i0 / n, i0 / n, lag_window)
    diode = {"i_avg_a": d_avg, "i_rms_a": d_rms, "conduction_w": dio["v_f0"] * d_avg + dio["r_f"] * d_rms**2}
    return {
        "duty": t_a / t_h,
        "duty_eff": (t_a - t_c) / t_h,
        "duty_loss": t_c / t_h,
        "i_in_avg_a": i_in,
        "i_l_valley_a": i_v,
        "i_l_peak_a": i_pk,
        "transformer_primary_rms_a": i_p_rms,
        "lagging_zvs_energy_j": 0.5 * l_lk * (i0 / n) ** 2,
        "primary": {"a_upper": lead, "a_lower": dict(lead), "b_upper": dict(lag), "b_lower": lag},
        "rectifier": {pos: dict(diode) for pos in ("a_upper", "a_lower", "b_upper", "b_lower")},
        "_l_o": l_o,
        "_i0": i0,
    }


def simulate(inp: dict, duty: float, l_o: float, n_steps: int = 200_000) -> dict:
    """Brute-force ideal circuit over one half period, steady state by bisection on i_o(0)."""
    v_in, v_out, n, l_lk, f = (inp[k] for k in ("v_in", "v_out", "n", "l_lk", "f_sw"))
    t_h = 0.5 / f
    dt = t_h / n_steps
    l_eff = l_o + l_lk / n**2

    def run(i0, record=False):
        # Just before t = 0: negative freewheeling, pair 2 conducts, n·i_p = −i_o.
        ip, io = -i0 / n, i0
        mode = "S" if l_lk > 0 else "P"
        if l_lk == 0:
            ip = i0 / n  # instant commutation for L_lk = 0
        ts, ips, ios = [0.0], [ip], [io]
        t = 0.0
        for k in range(n_steps):
            t_next = (k + 1) * dt
            v_ab = v_in if t < duty * t_h - 1e-18 else 0.0
            # The leading-leg instant is placed exactly: split the step there.
            t_b = duty * t_h
            if t < t_b < t_next:
                t_next = t_b
            h = t_next - t
            if mode == "S":
                dip, dio = v_ab / l_lk, -v_out / l_o
                # S → P when n·i_p reaches i_o (exact, slopes are constant inside the step).
                g0 = n * ip - io
                g1 = n * (ip + dip * h) - (io + dio * h)
                if g0 < 0 <= g1:
                    tau = -g0 / (n * dip - dio)
                    ip, io, t = ip + dip * tau, io + dio * tau, t + tau
                    mode = "P"
                    h = t_next - t
                    # Record the event (the valley of i_o) as a breakpoint of the waveform.
                    ts.append(t)
                    ips.append(ip)
                    ios.append(io)
                else:
                    ip, io, t = ip + dip * h, io + dio * h, t_next
                    h = 0.0
            if mode == "P" and h > 0:
                dio = (v_ab / n - v_out) / l_eff
                io += dio * h
                ip = io / n
                t = t_next
            ts.append(t)
            ips.append(ip)
            ios.append(io)
        return np.array(ts), np.array(ips), np.array(ios)

    if l_lk == 0:
        # No current-dependent duty loss: every level is periodic, the load sets it. Start at
        # the valley I_out − ΔI/2 and require periodicity instead.
        i0 = inp["i_out"] - inp["i_ripple"] / 2
        ts, ips, ios = run(i0)
        # 2e5 accumulated additions: rounding ~1e-11 relative.
        assert_close("periodic (L_lk = 0)", ios[-1], i0, 1e-10)
    else:
        lo, hi = 0.0, 3 * inp["i_out"]
        for _ in range(200):
            mid = 0.5 * (lo + hi)
            _, _, ios = run(mid)
            if ios[-1] - mid > 0:
                lo = mid
            else:
                hi = mid
            if hi - lo < 1e-13:
                break
        ts, ips, ios = run(0.5 * (lo + hi))
    return {
        "i_out": pwl_mean(list(ts), list(ios)),
        "ripple": float(ios.max() - ios.min()),
        "i_p_rms": pwl_rms(list(ts), list(ips)),
    }


def main() -> int:
    results = {}
    for cid in CASES:
        inp = load_case(cid)["input"]
        c = closed(inp)
        s = simulate(inp, c["duty"], c["_l_o"])
        # The simulation is exact per step except where an event falls inside a step
        # (resolved exactly above); remaining differences are rounding of 2e5 steps.
        assert_close("I_out", s["i_out"], inp["i_out"], 1e-9)
        assert_close("ripple", s["ripple"], inp["i_ripple"], 1e-9)
        assert_close("I_p,rms", s["i_p_rms"], c["transformer_primary_rms_a"], 1e-9)
        assert_close("power balance", inp["v_in"] * c["i_in_avg_a"], inp["v_out"] * inp["i_out"], 1e-9)
        assert_close("diode avg", c["rectifier"]["a_upper"]["i_avg_a"], inp["i_out"] / 2, 1e-12)
        results[cid] = c
    return check_cases(results, REL, ABS)


if __name__ == "__main__":
    sys.exit(main())
