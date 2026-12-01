"""Shared independent models for the magnetics loss cases (tests/reference/losses/**).

NumPy/SciPy and the standard library only; never imports Jouleon. SI units throughout:
P_v in W/m³, f in Hz, B in T, t in s, ρ in Ω·m, lengths in m, currents in A, temperatures in °C.

Sources:
- Steinmetz equation P_v = k·f^α·B̂^β (Steinmetz 1892, k in W/m³ with f in Hz and B̂ in T).
- iGSE: K. Venkatachalam, C. R. Sullivan, T. Abdallah, H. Tacca, "Accurate prediction of
  ferrite core loss with nonsinusoidal waveforms using only Steinmetz parameters", IEEE COMPEL
  2002, eqs. (7)-(9) and the piecewise-linear form (11).
- Dowell: P. L. Dowell, "Effects of eddy currents in transformer windings", Proc. IEE 113(8),
  1966, pp. 1387-1394.
- Copper: IEC 60028:1925 (International standard of resistance for copper), annealed copper
  at 20 °C: ρ20 = 1/58 Ω·mm²/m, constant-mass temperature coefficient α20 = 0.00393 1/K.
"""

from __future__ import annotations

import math
from fractions import Fraction

import numpy as np
from scipy import integrate, special

MU0 = 1.25663706212e-6  # H/m, CODATA 2018 (as tests/reference/field2d)
RHO20_CU = 1.0 / 58e6  # Ω·m, IEC 60028 annealed copper at 20 °C (1/58 Ω·mm²/m)
ALPHA20_CU = 0.00393  # 1/K, IEC 60028 at 20 °C
QUAD = dict(epsabs=0.0, epsrel=1e-13, limit=400)
# Fourier integrals can be exactly 0 (harmonics with sin(πnD) = 0): absolute floor in A·s.
QUAD_FOURIER = dict(epsabs=1e-15, epsrel=1e-13)


# --- Core loss -------------------------------------------------------------------------------


def steinmetz(k: float, alpha: float, beta: float, f: float, b_peak: float) -> float:
    """Original Steinmetz equation P_v = k·f^α·B̂^β (W/m³) for sinusoidal B."""
    return k * f**alpha * b_peak**beta


def cos_abs_integral_quad(alpha: float) -> float:
    """∫_0^{2π} |cos θ|^α dθ by quadrature (4 quarter waves)."""
    return 4.0 * integrate.quad(lambda th: math.cos(th) ** alpha, 0.0, math.pi / 2, **QUAD)[0]


def cos_abs_integral_gamma(alpha: float) -> float:
    """Closed form of ∫_0^{2π} |cos θ|^α dθ = 2·√π·Γ((α+1)/2)/Γ(α/2 + 1) (Beta function)."""
    return 2.0 * math.sqrt(math.pi) * math.gamma((alpha + 1) / 2) / math.gamma(alpha / 2 + 1)


def k_i(k: float, alpha: float, beta: float) -> float:
    """iGSE coefficient k_i = k / ((2π)^(α−1)·∫_0^{2π}|cos θ|^α·2^(β−α) dθ) (Venkatachalam eq. 8).

    Same unit as k. The integral is evaluated by quadrature and checked against the Gamma form.
    """
    q = cos_abs_integral_quad(alpha)
    assert abs(q / cos_abs_integral_gamma(alpha) - 1) < 1e-12
    return k / ((2 * math.pi) ** (alpha - 1) * q * 2 ** (beta - alpha))


def igse_waveform_quad(k: float, alpha: float, beta: float, b_of_t, db_of_t, period: float, breaks=()) -> float:
    """iGSE P_v = (1/T)∫_0^T k_i·|dB/dt|^α·(ΔB)^(β−α) dt by quadrature of a given waveform.

    ΔB is the peak-to-peak flux density of the period (single major loop, no minor loops),
    found from a dense sample of b_of_t. Returns W/m³.
    """
    t = np.linspace(0.0, period, 200001)
    b = np.array([b_of_t(x) for x in t])
    d_b = float(b.max() - b.min())
    edges = [0.0, *sorted(breaks), period]
    integral = sum(
        integrate.quad(lambda x: abs(db_of_t(x)) ** alpha, lo, hi, **QUAD)[0] for lo, hi in zip(edges, edges[1:])
    )
    return k_i(k, alpha, beta) * d_b ** (beta - alpha) * integral / period


def igse_pwl_samples(k: float, alpha: float, beta: float, t: list[float], b: list[float], n: int = 4001) -> float:
    """iGSE of a piecewise-linear B(t) from a dense resampling and finite differences.

    Each segment is resampled at n points; the finite-difference slope is exact for a linear
    segment, so this checks the per-segment closed form by a different evaluation (W/m³).
    """
    period = t[-1] - t[0]
    acc = 0.0
    for (t0, t1), (b0, b1) in zip(zip(t, t[1:]), zip(b, b[1:])):
        ts = np.linspace(t0, t1, n)
        bs = np.interp(ts, [t0, t1], [b0, b1])
        acc += float(np.sum(np.abs(np.diff(bs) / np.diff(ts)) ** alpha * np.diff(ts)))
    d_b = max(b) - min(b)
    return k_i(k, alpha, beta) * d_b ** (beta - alpha) * acc / period


def igse_triangle_closed(k: float, alpha: float, beta: float, f: float, d_b: float, duty: float) -> float:
    """Closed-form iGSE of a two-segment triangle (rise D·T, fall (1−D)·T), W/m³:
    P_v = k_i·ΔB^β·f^α·(D^(1−α) + (1−D)^(1−α))."""
    return k_i(k, alpha, beta) * d_b**beta * f**alpha * (duty ** (1 - alpha) + (1 - duty) ** (1 - alpha))


# --- Copper resistivity ----------------------------------------------------------------------


def rho_copper(t_c: float, rho20: float = RHO20_CU, alpha20: float = ALPHA20_CU) -> float:
    """ρ(T) = ρ20·(1 + α20·(T − 20 °C)) (Ω·m)."""
    return rho20 * (1 + alpha20 * (t_c - 20.0))


def r_ratio_inferred_zero(t_c: float, alpha20: float = ALPHA20_CU) -> float:
    """R(T)/R(20 °C) in the 'inferred zero-resistance temperature' form (T0 + T)/(T0 + 20) with
    T0 = 1/α20 − 20 °C (234.45 °C for α20 = 0.00393, the 234.5 of IEC 60287)."""
    t0 = 1.0 / alpha20 - 20.0
    return (t0 + t_c) / (t0 + 20.0)


def skin_depth(f: float, rho: float, mu_r: float = 1.0) -> float:
    """δ = √(ρ/(π·f·μ0·μ_r)) (m)."""
    return math.sqrt(rho / (math.pi * f * MU0 * mu_r))


# --- Dowell ----------------------------------------------------------------------------------


def dowell_closed(delta: float, m: int) -> float:
    """Dowell factor F_R = φ1(Δ) + (2/3)(m² − 1)·φ2(Δ),
    φ1 = Δ(sinh 2Δ + sin 2Δ)/(cosh 2Δ − cos 2Δ), φ2 = Δ(sinh Δ − sin Δ)/(cosh Δ + cos Δ)."""
    d = delta

    def sech(x: float) -> float:
        # 1/cosh without overflow for large x (1/cosh(x) = 2·e^(−x)/(1 + e^(−2x))).
        e = math.exp(-x)
        return 2.0 * e / (1.0 + e * e)

    # Same ratios with numerator and denominator divided by cosh, so large Δ (high
    # harmonics of a thick winding) does not overflow: sinh/cosh = tanh.
    s2, s1 = sech(2 * d), sech(d)
    phi1 = d * (math.tanh(2 * d) + math.sin(2 * d) * s2) / (1.0 - math.cos(2 * d) * s2)
    phi2 = d * (math.tanh(d) - math.sin(d) * s1) / (1.0 + math.cos(d) * s1)
    return phi1 + 2.0 / 3.0 * (m * m - 1) * phi2


def dowell_ode(h: float, rho: float, f: float, m: int) -> float:
    """Dowell factor from a numerical 1D eddy-current solve, layer by layer (no hyperbolic
    functions). Layer p (1..m) of a foil winding filling the window height b_w: H(x) obeys
    H'' = jωμ0σ·H on 0 ≤ x ≤ h, H(0) = (p − 1)·H1, H(h) = p·H1 (Ampère, H1 = I/b_w; H = 0
    outside the winding on the inner side). Loss per unit area (1/(2σ))∫|H'|² dx; DC loss of a
    layer H1²/(2σh). F_R = Σ_p P_p / (m·P_dc). H1 = 1 A/m (linear problem)."""
    sigma = 1.0 / rho
    q = 1j * 2 * math.pi * f * MU0 * sigma

    def shoot(h0: complex, dh0: complex):
        # state: H, H', ∫|H'|² dx (the integral is real but carried as complex)
        sol = integrate.solve_ivp(
            lambda x, s: [s[1], q * s[0], abs(s[1]) ** 2],
            (0.0, h),
            np.array([h0, dh0, 0.0], dtype=complex),
            method="DOP853",
            rtol=1e-12,
            atol=1e-30,
        )
        return sol.y[:, -1]

    # Fundamental solutions for the boundary-value problem (linear): H(h) = a·H0 + b·H0'
    u1 = shoot(1.0, 0.0)[0]
    u2 = shoot(0.0, 1.0)[0]
    p_dc = 1.0 / (2 * sigma * h)
    total = 0.0
    for p in range(1, m + 1):
        h0, h1 = float(p - 1), float(p)
        dh0 = (h1 - h0 * u1) / u2
        end = shoot(h0, dh0)
        assert abs(end[0] - h1) < 1e-9 * max(h1, 1.0)
        total += end[2].real / (2 * sigma)
    return total / (m * p_dc)


# --- Triangle current spectrum ---------------------------------------------------------------


def triangle_harmonic_rms(n: int, d_i: float, duty: float) -> float:
    """RMS of harmonic n of a triangle ripple of peak-to-peak ΔI, rising during D·T:
    Î_n = ΔI·|sin(π·n·D)|/(π²·n²·D·(1 − D)), I_n,rms = Î_n/√2 (A)."""
    return d_i * abs(math.sin(math.pi * n * duty)) / (math.pi**2 * n * n * duty * (1 - duty)) / math.sqrt(2)


def triangle_harmonic_rms_quad(n: int, i_dc: float, d_i: float, duty: float) -> float:
    """Same RMS from the Fourier integrals of the waveform itself (T = 1 s): QUADPACK QAWO
    (quad with weight cos/sin), per linear segment. i_dc is part of the waveform; its share of
    each segment integral cancels over the period, as it must for n ≥ 1."""

    def i_of_t(t):
        if t <= duty:
            return i_dc - d_i / 2 + d_i * t / duty
        return i_dc + d_i / 2 - d_i * (t - duty) / (1 - duty)

    w = 2 * math.pi * n
    segs = ((0.0, duty), (duty, 1.0))
    a = 2 * sum(integrate.quad(i_of_t, lo, hi, weight="cos", wvar=w, **QUAD_FOURIER)[0] for lo, hi in segs)
    b = 2 * sum(integrate.quad(i_of_t, lo, hi, weight="sin", wvar=w, **QUAD_FOURIER)[0] for lo, hi in segs)
    return math.hypot(a, b) / math.sqrt(2)


def sin2_dirichlet(s: float, duty: float) -> float:
    """Exact infinite series Σ_{n≥1} sin²(π·n·D)/n^s for rational D = p/q (Hurwitz zeta):
    Σ_{r=1}^{q} sin²(π·r·D)·q^(−s)·ζ(s, r/q)."""
    frac = Fraction(duty).limit_denominator(1000)
    assert abs(float(frac) - duty) < 1e-15, "D must be a simple rational number"
    q = frac.denominator
    return sum(math.sin(math.pi * r * duty) ** 2 * q ** (-s) * float(special.zeta(s, r / q)) for r in range(1, q + 1))
