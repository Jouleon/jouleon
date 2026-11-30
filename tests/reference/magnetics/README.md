# Magnetics reference cases

Cases for the magnetics loss models beyond those in [`../losses/`](../losses/README.md).

## Steinmetz fit range for triangular flux (P6-CORE-01)

A Steinmetz fit (k, α, β) is measured with sinusoidal flux in a frequency range. For a
triangular or piecewise-linear flux the iGSE (Venkatachalam et al., IEEE COMPEL 2002,
eq. (11)) evaluates every linear segment j at the slope |ΔB_j|/Δt_j and the period's swing ΔB:

```text
p_seg,j = k_i · ΔB^(β−α) · (|ΔB_j|/Δt_j)^α
```

A symmetric triangle (D = 1/2) of the same swing ΔB and frequency f has the slope 2·f·ΔB and
the density `k_i·ΔB^β·(2f)^α`. The two are equal at the **equivalent frequency**

```text
f_eq,j = |ΔB_j| / (2 · ΔB · Δt_j)     → 1/(2·Δt_j) for a full-swing ramp
```

so the fit range must hold at f_eq,j (and at B̂ = ΔB/2), not at the fundamental. This is the
per-segment view of the composite waveform hypothesis (Sullivan, Harris, Herbert, APEC 2010)
and of Mühlethaler et al., IEEE TPEL 27(2), 2012. For a triangle of frequency f with rise
fraction D: `f_rise = f/(2D)`, `f_fall = f/(2(1−D))`.

For a general piecewise-linear flux the check groups the segments into ramps (monotonic runs
between turning points; reversals below 1e-3·ΔB and idle segments slower than 1 % of the
ramp's mean slope ignored) and uses ΔB_k and Δt_k of each ramp, so a sampled sine of
frequency f gives f_eq ≈ f. For the two-ramp triangles of these cases this is the formula above.

Note on the idle rule for curved ramps (physics review): the flux-weighted mean slope of a sine
half wave is (π/4)·B'_max, so segments with |cos θ| < 0.01·π/4 are dropped from Δt_k. That is
a fraction (2/π)·asin(0.01·π/4) ≈ 0.5 % of each half period once the sampling resolves it:
f_eq = f exactly at 64 samples per period, 1.0040·f at 1000 and 1.0050·f at 10⁵ (independent
re-implementation in Python). A sine within 0.5 % below f_max can therefore warn when it is
finely sampled.

The oracle ([`triangle_fit_oracle.py`](triangle_fit_oracle.py), standard library only) does not
use this formula: it finds f_eq by bisection on the loss equality above, and computes the core
loss from the two-segment closed form `P_v = k_i·ΔB^β·f^α·(D^(1−α) + (1−D)^(1−α))`
(Venkatachalam 2002, eq. (13)).

Material in both cases: the values of the generic `example-ferrite` written out inline
(k = 1.5 W/m³, α = 1.4, β = 2.5; fit 20 … 500 kHz, B̂ 0.02 … 0.3 T; illustrative, no
datasheet), V_e = 3 cm³.

| Case | Input | f_eq (rise, fall) | Warnings |
|------|-------|-------------------|----------|
| `fit-range-triangle-symmetric` | f = 100 kHz, ΔB = 0.2 T, D = 0.5 | 100 kHz, 100 kHz | none |
| `fit-range-triangle-asymmetric` | f = 250 kHz, ΔB = 0.1 T, D = 0.2 | 625 kHz, 156.25 kHz | frequency 625 kHz > 500 kHz |

Tolerances: f_eq rel 1e-12 (one division in the tool; bisection converged to rounding in the
oracle), losses rel 1e-9 (closed-form powers and the Gamma function of k_i, as in
`losses/igse-triangle`).
