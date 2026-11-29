# Harmonic copper loss of a buck inductor current, R_ac ∝ √f above a corner

Status **`pending`** (written in P5-VER-02, #136; activated by P5-AI-06, #139). Tool
`magnetics_losses` (`winding.current.kind = "triangle"`, `winding.f_r.kind = "table"`),
schema proposal in [`../README.md`](../README.md).

## Input

Buck inductor current: I_dc = 10 A, ripple ΔI = 6 A peak to peak, rising during D = 0.25 of the
period, f = 100 kHz, N = 32 harmonics. Winding R_dc,20 = 10 mΩ, copper, T = 20 °C (R_dc = R20).
F_R model: F_R(f) = 1 for f ≤ f_c, √(f/f_c) above, f_c = 150 kHz (the high-frequency skin
asymptote R_ac ∝ √f, e.g. of a round wire, a/(2δ) ∝ √f). It is given as a table at exactly
the 32 harmonic frequencies n·f, F_R = max(1, √(n/1.5)), so the result does not depend on how
the tool interpolates between table points (open question 3 in `../README.md`).

## Derivation

**Spectrum.** The ripple's derivative is piecewise constant (ΔI/(DT) and −ΔI/((1−D)T)), so its
Fourier coefficients follow in one line and, divided by jnω,

Î_n = ΔI·|sin(π·n·D)| / (π²·n²·D·(1 − D)),   I_n,rms = Î_n/√2,

I_n,rms² = c·sin²(πnD)/n⁴ with c = ΔI²/(2π⁴D²(1 − D)²) = 5.2561829 A².
Check (Parseval): c·Σ sin²(πnD)/n⁴ = ΔI²/12 = 3 A², so I_rms² = I_dc² + ΔI²/12. At D = 1/4 every
fourth harmonic vanishes (sin(πn/4) = 0 for n = 4, 8, …).

**Loss.** P = I_dc²·R_dc + Σ_{n≥1} I_n,rms²·R_dc·F_R(n·f). With F_R = 1 for n = 1 and
√(n·f/f_c) = g·√n, g = √(f/f_c) = 0.8164966, for n ≥ 2:

P_ac = R_dc·c·[s_1 + g·(S(3.5) − s_1)],  s_1 = sin²(π/4) = 1/2,
S(s) = Σ_{n≥1} sin²(πnD)/n^s = Σ_{r=1}^{4} sin²(πr/4)·4^(−s)·ζ(s, r/4) (Hurwitz zeta, exact
for rational D) = 0.60435940 for s = 3.5.

| Quantity | Value |
|----------|-------|
| P_dc = I_dc²·R_dc | 1.0 W |
| P_ac (infinite series) | 0.0307596603 W (F_R ≡ 1 would give ΔI²/12·R_dc = 0.03 W) |
| P_winding | 1.0307596603 W |
| I_rms = √(I_dc² + ΔI²/12) | 10.148891565 A |
| harmonic 1: I_1,rms, F_R | 1.6211389383 A, 1 |
| harmonic 2, 3: F_R | √(4/3) = 1.1547005, √2 = 1.4142136 |

Largest terms: n = 1: 26.28 mW, n = 2: 3.79 mW, n = 3: 0.46 mW, n = 5, 6: 0.08 mW each.

## Tolerance

The tool truncates the series at N = 32 (or, with a larger internal N, uses the table's clamped
value F_R(32·f) above it, which lies between the truncated and the full sum). The remainder
after N with sin² ≤ 1 and F_R = g·√n:

Σ_{n>N} I_n,rms²·R_dc·F_R ≤ R_dc·c·g·∫_N^∞ x^(−3.5) dx = R_dc·c·g·N^(−2.5)/2.5 = 2.96·10⁻⁶ W

(actual remainder 1.48·10⁻⁶ W). So P_ac and P_winding: abs 3·10⁻⁶ W (relative 1e-4 of P_ac,
still 250 times smaller than ignoring F_R, 7.6·10⁻⁴ W, or a factor 2 for peak instead of RMS
amplitudes). I_rms: Σ_{n>N} I_n,rms² ≤ c/(3N³) = 5.3·10⁻⁵ A², ΔI_rms ≤ 2.6·10⁻⁶ A → abs
3·10⁻⁶ A (and exact if the tool takes the closed-form RMS). Single harmonics, P_dc and table
values: rel 1e-9 (closed form).

## Oracle

`oracle.py` computes the harmonic RMS values n ≤ 32 from the Fourier integrals of the
waveform (QUADPACK QAWO per segment, agreement with the closed form ≤ 1e-12) and sums the
series directly to n = 2·10⁶ (remainder < 10⁻¹⁶ W), then asserts the Hurwitz closed form
(≤ 1e-10), Parseval, and that the remainder after 32 harmonics lies inside the bound above.
Agreement with the case: ≤ 1e-16 W.
