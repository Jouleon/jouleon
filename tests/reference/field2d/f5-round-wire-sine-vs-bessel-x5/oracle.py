#!/usr/bin/env python3
"""Oracle for field2d/f5-round-wire-sine-vs-bessel-x5 (same as f5-round-wire-sine-vs-bessel, a/δ = 5): Bessel solution of a round wire with a
coaxial return, (1) at s = jω (the continuous sinusoidal steady state, Z'(ω)) and (2) at the
backward-Euler effective frequency s_h = (1 − e^(−jωh))/h, which is the exact discrete steady
state of the time-stepped (space-continuous) diffusion equation under a sampled sine.

Usage: python3 tests/reference/field2d/f5-round-wire-sine-vs-bessel-x5/oracle.py  (exit 0 = case.json agrees)
"""

import cmath
import math
import sys
from pathlib import Path

from scipy import integrate, special

_ref = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(_ref / "field2d"), str(_ref)]
import field2d_oracle as fo  # noqa: E402
import oracle_util  # noqa: E402


def k_of(s: complex, sigma: float, mu: float) -> complex:
    """Wave number of −∇²A + μσ·s·A = …: k² = −s·μ·σ (k·J0/J1 is even in k, branch-free)."""
    return cmath.sqrt(-s * mu * sigma)


def z_per_m(s: complex, a: float, b: float, sigma: float, mu_r: float) -> complex:
    """Z'(s) = k·J0(ka)/(2π·a·σ·J1(ka)) + s·μ0/(2π)·ln(b/a) (Ω/m): internal plus gap term."""
    k = k_of(s, sigma, fo.MU0 * mu_r)
    z_int = k * special.jv(0, k * a) / (2 * math.pi * a * sigma * special.jv(1, k * a))
    return z_int + s * fo.MU0 / (2 * math.pi) * math.log(b / a)


def loss_per_m(s: complex, a: float, sigma: float, mu_r: float, i_peak: float) -> float:
    """½·∫|Ĵ|²/σ dA (W/m) with Ĵ(r) = Î·k·J0(kr)/(2π·a·J1(ka)) (∫Ĵ dA = Î)."""
    k = k_of(s, sigma, fo.MU0 * mu_r)
    norm = abs(k / (2 * math.pi * a * special.jv(1, k * a))) ** 2
    val, _ = integrate.quad(lambda r: abs(special.jv(0, k * r)) ** 2 * 2 * math.pi * r, 0, a, epsabs=0, epsrel=1e-13)
    return 0.5 * i_peak**2 * norm * val / sigma


def compute(inp: dict) -> dict:
    g, m, w = inp["geometry"], inp["materials"], inp["waveform"]
    a, b, sigma, mu_r = g["radius"], g["r_return"], m["sigma"], m.get("mu_r", 1.0)
    f, i_pk, h, lz = w["f"], w["amplitude"], inp["h"], inp.get("length_z", 1.0)
    om = 2 * math.pi * f
    s_w = 1j * om
    s_h = (1 - cmath.exp(-1j * om * h)) / h
    z_w = z_per_m(s_w, a, b, sigma, mu_r)
    z_h = z_per_m(s_h, a, b, sigma, mu_r)
    # cross-checks: Z'(jω) equals the shared round-wire closed form; at s = jω the loss equals
    # ½·Re Z'·|Î|² (energy theorem)
    z_ref = fo.round_wire_z(a, sigma, f) + 1j * om * fo.MU0 / (2 * math.pi) * math.log(b / a)
    assert abs(z_w / z_ref - 1) < 1e-12
    assert abs(loss_per_m(s_w, a, sigma, mu_r, 1.0) / (0.5 * z_w.real) - 1) < 1e-9
    return {
        "fundamental": {
            "i_peak_a": i_pk,
            "x_ohm_per_m": z_w.imag,
            "r_ohm_per_m": z_h.real,
            # R' from the mean loss, 2·P̄/(Î²·l_z), of the continuous sinusoidal steady state
            # (README "R' from the mean loss"): by the energy theorem asserted above
            # (½·∫|Ĵ|²/σ dA = ½·Re Z'(jω)·Î²) this is Re Z'(jω).
            "r_loss_ohm_per_m": 2 * loss_per_m(s_w, a, sigma, mu_r, i_pk) / i_pk**2,
            "l_h_per_m": z_w.imag / om,
        },
        "p_mean_w": lz * loss_per_m(s_h, a, sigma, mu_r, i_pk),
        # for the README: values at s = jω and the a/δ of the case
        "info": {"a_over_delta": a / fo.skin_depth(f, sigma, fo.MU0 * mu_r), "z_w": z_w, "z_h": z_h,
                 "p_w_jw": lz * 0.5 * z_w.real * i_pk**2, "p_w_sh_int": lz * loss_per_m(s_h, a, sigma, mu_r, i_pk)},
    }


if __name__ == "__main__":
    oracle_util.run(__file__, compute, rel_tol=1e-9)
