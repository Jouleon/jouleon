#!/usr/bin/env python3
"""Oracle for transient/buck-mode3-inductor-ccm: inductor core and winding losses of the mode-3
buck (CCM, triangle current) = the analytic operating-point model.

Expected values (route 1, analytic): ΔB = (V_in − V_out)·D/(f·N·A_e), iGSE triangle closed form
(Venkatachalam 2002) times V_e; winding P = R_dc(T)·(I² + Σ_n I_n,rms²·F_R(n·f, T)) with the
closed-form triangle harmonics (n ≤ 20 000, remainder < 1e-12 W) and Dowell F_R with ρ(T) in δ;
T from T = T_a + R_th·(P_core + P_w(T)) (brentq).

Route 2 (what mode 3 does, as a check): sample the triangle current at dt = 5 ns (1000 points
per period, the case's dt_max), FFT, winding loss per FFT harmonic; must agree with route 1
within 1e-3 (aliasing / truncation at harmonic 500).

Usage: python3 tests/reference/transient/buck-mode3-inductor-ccm/oracle.py
"""

import math
import sys
from pathlib import Path

import numpy as np
from scipy import optimize

here = Path(__file__).resolve()
sys.path[:0] = [str(here.parents[2] / "losses"), str(here.parents[2])]
import magnetics_oracle as mo  # noqa: E402
import oracle_util  # noqa: E402

def f_r(ac: dict, f: float, t: float, alpha_t: float) -> float:
    rho = ac["rho_20"] * (1 + alpha_t * (t - 20.0))
    return mo.dowell_closed(math.sqrt(ac["porosity"]) * ac["thickness"] / mo.skin_depth(f, rho), ac["layers"])


def winding_sum(spectrum, i_dc, r_dc_20, alpha_t, ac, f0, t):
    """P_w in W of I_dc and the harmonic RMS list (harmonic n at n·f0)."""
    s = i_dc**2 + sum(i * i * f_r(ac, n * f0, t, alpha_t) for n, i in spectrum if i > 0)
    return r_dc_20 * (1 + alpha_t * (t - 20.0)) * s


def solve(inp: dict, spectrum) -> dict:
    ind = inp["inductor"]
    v_in, d, f = inp["v_in"], inp["duty"], inp["f_sw"]
    v_out = d * v_in
    d_b = (v_in - v_out) * d / (f * ind["turns"] * ind["a_e"])
    c = ind["core"]
    p_core = mo.igse_triangle_closed(c["k"], c["alpha"], c["beta"], f, d_b, d) * ind["v_e"]
    w = ind["winding"]
    r_th, t_a = ind["thermal"]["r_th"], inp["t_ambient"]

    def pw(t):
        return winding_sum(spectrum, inp["load"]["i"], w["r_dc_20"], w["alpha_t"], w["ac_factor"], f, t)

    t_l = optimize.brentq(lambda t: t - t_a - r_th * (p_core + pw(t)), t_a, t_a + 500, xtol=1e-12)
    return {"inductor": {"p_core_w": p_core, "p_winding_w": pw(t_l), "t_winding_c": t_l,
                         "delta_b_t": d_b}}


def compute(inp: dict) -> dict:
    v_in, d, f, l = inp["v_in"], inp["duty"], inp["f_sw"], inp["l"]
    d_i = (v_in - d * v_in) * d / (l * f)
    i_dc = inp["load"]["i"]  # A, current-sink load = mean inductor current
    assert d_i / 2 < i_dc  # CCM
    spec1 = [(n, mo.triangle_harmonic_rms(n, d_i, d)) for n in range(1, 20001)]
    r1 = solve(inp, spec1)
    # Route 2: sampled current (dt = T/1000) → FFT spectrum
    m = 1000
    t = np.arange(m) / m
    i = np.where(t <= d, i_dc - d_i / 2 + d_i * t / d, i_dc + d_i / 2 - d_i * (t - d) / (1 - d))
    c = np.fft.rfft(i) / m
    spec2 = [(n, math.sqrt(2) * abs(c[n])) for n in range(1, m // 2)]
    r2 = solve(inp, spec2)
    for k in ("p_core_w", "p_winding_w"):
        dev = r2["inductor"][k] / r1["inductor"][k] - 1
        print(f"  route 2 (FFT of the sampled current) {k}: {r2['inductor'][k]:.9g}, {dev:+.1e}")
        assert abs(dev) < 1e-3, (k, dev)
    p_ac = r1["inductor"]["p_winding_w"] - winding_sum([], i_dc, inp["inductor"]["winding"]["r_dc_20"], inp["inductor"]["winding"]["alpha_t"], None, f, r1["inductor"]["t_winding_c"])
    print(f"  AC (ripple) part of the winding loss: {p_ac:.9g} W ({p_ac / r1['inductor']['p_winding_w']:.1%})")
    print(f"  ΔI = {d_i:.9g} A, ΔB = {r1['inductor']['delta_b_t']:.9g} T")
    return r1


if __name__ == "__main__":
    # Closed forms, series remainder < 1e-12 W, brentq xtol 1e-12 K: 1e-9 is slack.
    oracle_util.run(__file__, compute, rel_tol=1e-9)
