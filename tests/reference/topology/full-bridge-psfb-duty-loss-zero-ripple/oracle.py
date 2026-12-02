#!/usr/bin/env python3
"""Oracle for topology/full-bridge-psfb-duty-loss-zero-ripple (V23-VER-02 part 2, #239).

Phase-shifted full bridge with leakage L_lk and an ideal current-source output (ripple 0, i.e.
L_o → ∞, i_o = I_out). Two routes, standard library only, never imports Jouleon:

1. closed form (Sabate, Vlatkovic, Ridley, Lee, Cho, APEC 1990; Mohan, Undeland, Robbins,
   *Power Electronics*, 3rd ed., ch. 10): the primary current reverses from −I/n to +I/n at
   V_in/L_lk while all four rectifiers conduct, t_c = 2·L_lk·I_out/(n·V_in), duty loss
   ΔD = t_c/(T/2) = 4·f·L_lk·I_out/(n·V_in), D = n·V_out/V_in + ΔD;
2. a time-stepping simulation of the ideal circuit that only knows the bridge pattern, KVL and
   the rectifier rule (all four diodes while |n·i_p| < I_out, one pair after), with the primary
   duty found by bisection so that the mean rectifier output voltage equals V_out.

The two routes must agree to 1e-12 (duty) and 1e-9 (RMS); the result uses route 1.
Usage: python3 tests/reference/topology/full-bridge-psfb-duty-loss-zero-ripple/oracle.py
"""

import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import oracle_util  # noqa: E402


def pwl(ts, ys):
    """(mean, mean square) of the piecewise-linear waveform through (t_k, y_k)."""
    s1 = s2 = 0.0
    for k in range(len(ts) - 1):
        h, a, b = ts[k + 1] - ts[k], ys[k], ys[k + 1]
        s1 += h * (a + b) / 2
        s2 += h * (a * a + a * b + b * b) / 3
    span = ts[-1] - ts[0]
    return s1 / span, s2 / span


def simulate(v_in, v_out, i_out, n, l_lk, f, steps=20000):
    """Route 2: (duty, t_c, i_p breakpoints over the positive half period)."""
    t_h = 0.5 / f

    def half(duty):
        # t = 0: lagging-leg transition, v_ab = +V_in until duty·T/2; i_p starts at −I/n.
        t, ip = 0.0, -i_out / n
        ts, ips, t_c = [0.0], [ip], None
        v_mean = 0.0
        dt = t_h / steps
        while t < t_h - 1e-18:
            t_next = min(t + dt, t_h)
            t_b = duty * t_h
            if t < t_b < t_next:
                t_next = t_b
            v_ab = v_in if t < t_b else 0.0
            h = t_next - t
            if t_c is None:
                # All four diodes conduct: rectifier output 0, L_lk sees v_ab.
                slope = v_ab / l_lk
                if slope > 0 and n * (ip + slope * h) >= i_out:
                    tau = (i_out / n - ip) / slope
                    t, ip, t_c = t + tau, i_out / n, t + tau
                    ts.append(t)
                    ips.append(ip)
                    continue
                ip += slope * h
            else:
                # One pair conducts: i_p = I/n, rectifier output v_ab/n.
                v_mean += v_ab / n * h
            t = t_next
            ts.append(t)
            ips.append(ip)
        return v_mean / t_h, t_c, ts, ips

    lo, hi = 0.0, 1.0
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if half(mid)[0] < v_out:
            lo = mid
        else:
            hi = mid
        if hi - lo < 1e-15:
            break
    duty = 0.5 * (lo + hi)
    _, t_c, ts, ips = half(duty)
    return duty, t_c, ts, ips


def compute(inp):
    v_in, v_out, i_out, n, l_lk, di, f = (
        inp[k] for k in ("v_in", "v_out", "i_out", "n", "l_lk", "i_ripple", "f_sw")
    )
    assert di == 0.0, "this oracle covers the zero-ripple (current-source output) case"
    assert inp["primary_device"]["r_ds_on_tc"] == 0.0
    t_h = 0.5 / f
    i = i_out / n
    # Route 1: closed form.
    t_c = 2 * l_lk * i_out / (n * v_in)
    d_eff = n * v_out / v_in
    d_loss = 4 * f * l_lk * i_out / (n * v_in)
    duty = d_eff + d_loss
    t_a = duty * t_h
    ms_p = i * i * (1 - 2 * t_c / (3 * t_h))
    # Route 2 and self-checks.
    d2, t_c2, ts, ips = simulate(v_in, v_out, i_out, n, l_lk, f)
    if abs(d2 - duty) > 1e-12 or abs(t_c2 - t_c) > 1e-12 * t_h:
        raise AssertionError(f"duty {d2} vs {duty}, t_c {t_c2} vs {t_c}")
    if abs(pwl(ts, ips)[1] - ms_p) > 1e-9 * ms_p:
        raise AssertionError(f"primary mean square {pwl(ts, ips)[1]} vs {ms_p}")
    if abs(d_loss - t_c / t_h) > 1e-15:
        raise AssertionError("duty loss")
    # Signed averages over one period (drain → source). Leading switch a_upper: −i_p of the
    # negative half's freewheeling [T/2 + t_a, T), then the commutation and the active interval
    # of the positive half [0, t_a]. Lagging switch b_lower: i_p over the positive half.
    lead = pwl([0.0, t_h - t_a, t_h - t_a + t_c, t_h], [-i, -i, i, i])[0] / 2
    lag = pwl([0.0, t_c, t_h], [-i, i, i])[0] / 2
    i_in = pwl([0.0, t_c, t_a], [-i, i, i])[0] * t_a / t_h
    if abs(v_in * i_in - v_out * i_out) > 1e-12 * v_out * i_out:
        raise AssertionError(f"power balance {v_in * i_in} vs {v_out * i_out}")
    rect_avg, rect_ms = pwl([0.0, t_c, t_h, t_h + t_c, 2 * t_h], [0.0, i_out, i_out, 0.0, 0.0])
    r_p = inp["primary_device"]["r_ds_on_25"]
    d = inp["rectifier_diode"]

    def switch(avg):
        return {
            "i_rms_a": math.sqrt(ms_p / 2),
            "i_avg_a": avg,
            "i_on_a": -i,
            "i_off_a": i,
            "conduction_w": ms_p / 2 * r_p,
        }

    diode = {
        "i_avg_a": rect_avg,
        "i_rms_a": math.sqrt(rect_ms),
        "conduction_w": d["v_f0"] * rect_avg + d["r_f"] * rect_ms,
    }
    return {
        "duty": duty,
        "duty_eff": d_eff,
        "duty_loss": d_loss,
        "t_commutation_s": t_c,
        "i_in_avg_a": i_in,
        "i_l_valley_a": i_out,
        "i_l_peak_a": i_out,
        "transformer_primary_rms_a": math.sqrt(ms_p),
        "lagging_zvs_energy_j": 0.5 * l_lk * i * i,
        "primary": {"a_upper": switch(lead), "a_lower": switch(lead), "b_upper": switch(lag), "b_lower": switch(lag)},
        "rectifier": {p: dict(diode) for p in ("a_upper", "a_lower", "b_upper", "b_lower")},
    }


if __name__ == "__main__":
    oracle_util.run(__file__, compute, rel_tol=1e-9, abs_tol=1e-12)
