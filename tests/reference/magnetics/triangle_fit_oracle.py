"""Shared oracle for the magnetics/fit-range-triangle-* cases (standard library only).

Route, independent of Jouleon's closed form f_eq = |ΔB_j|/(2·ΔB·Δt_j):

1. iGSE loss density while on a ramp of the triangle (Venkatachalam et al., IEEE COMPEL 2002,
   eq. (11)): p_seg = k_i·ΔB^(β−α)·|ΔB/Δt|^α, with k_i from the Gamma form of
   ∫₀^{2π}|cos θ|^α dθ = 2·√π·Γ((α+1)/2)/Γ(α/2+1).
2. The equivalent frequency is *defined* as the frequency of the symmetric triangle (D = 1/2,
   same ΔB) with the same iGSE density, found by bisection on
   P_v,sym(f) = k_i·ΔB^β·f^α·2·(1/2)^(1−α) − p_seg = 0 (monotone in f).
3. Fit-range warnings: every distinct ramp f_eq outside [f_min, f_max], B̂ = ΔB/2 outside
   [b_peak_min, b_peak_max] (inclusive bounds).

The core loss density is the closed form P_v = k_i·ΔB^β·f^α·(D^(1−α) + (1−D)^(1−α))
(Venkatachalam 2002, eq. (13) for two linear segments).
"""

from __future__ import annotations

import math


def k_i(k: float, alpha: float, beta: float) -> float:
    cos_int = 2.0 * math.sqrt(math.pi) * math.gamma((alpha + 1) / 2) / math.gamma(alpha / 2 + 1)
    return k / ((2 * math.pi) ** (alpha - 1) * cos_int * 2 ** (beta - alpha))


def p_v_triangle(k, alpha, beta, f, d_b, duty):
    return k_i(k, alpha, beta) * d_b**beta * f**alpha * (duty ** (1 - alpha) + (1 - duty) ** (1 - alpha))


def f_eq_by_loss_equivalence(k, alpha, beta, d_b, dt):
    """Symmetric-triangle frequency (Hz) with the iGSE density of a full-swing ramp of length dt (s)."""
    p_seg = k_i(k, alpha, beta) * d_b ** (beta - alpha) * (d_b / dt) ** alpha
    lo, hi = 1.0, 1e12
    for _ in range(200):
        mid = math.sqrt(lo * hi)
        if p_v_triangle(k, alpha, beta, mid, d_b, 0.5) < p_seg:
            lo = mid
        else:
            hi = mid
    return math.sqrt(lo * hi)


def compute(inp: dict, expect_warnings: list[str]) -> dict:
    c = inp["core"]
    s, r = c["steinmetz"], c["fit_range"]
    fl = c["flux"]
    assert fl["kind"] == "triangle"
    f, d_b, duty = fl["f"], fl["delta_b"], fl["duty"]
    k, a, b = s["k"], s["alpha"], s["beta"]
    period = 1.0 / f
    ramps = [duty * period, (1 - duty) * period]
    f_eq = [f_eq_by_loss_equivalence(k, a, b, d_b, dt) for dt in ramps]
    warn = []
    for i, x in enumerate(f_eq):
        if any(abs(x / y - 1) < 1e-12 for y in f_eq[:i]):
            continue
        if not r["f_min"] <= x <= r["f_max"]:
            warn.append(f"frequency {round(x)} Hz")
    if not r["b_peak_min"] <= d_b / 2 <= r["b_peak_max"]:
        warn.append("peak flux density")
    assert len(warn) == len(expect_warnings), (warn, expect_warnings)
    for w, e in zip(warn, expect_warnings):
        assert e in w or w in e, (warn, expect_warnings)
    p_v = p_v_triangle(k, a, b, f, d_b, duty)
    return {
        "core": {
            "p_v_w_per_m3": p_v,
            "p_core_w": p_v * c["v_e"],
            "f_eq_hz": f_eq,
        },
        "total_w": p_v * c["v_e"],
    }
