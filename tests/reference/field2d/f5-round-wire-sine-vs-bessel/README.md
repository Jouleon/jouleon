# Solid round wire with a sinusoidal current (F5 vs. the Bessel solution)

Status **`active`**, **slow** (≈ 6 s in a release build, minutes in debug; runs in the release
`jouleon check tests/reference` of CI and `scripts/check.sh`). V12-VER-01, issue #186. Tool
`field2d_transient`, template `solid_round_wire`, mode `current_driven`. The companion case
`f5-round-wire-sine-vs-bessel-x5` is the same at a/δ = 5 (f = 109.18 kHz, 4 periods).
Acceptance 2 of issue #181.

## Input

Copper wire a = 1 mm (σ = 5.8·10⁷ S/m, μ_r = 1) with a coaxial return at b = 10 mm (A = 0),
l_z = 0.5 m, i(t) = 2 A·sin(ωt) from t = 0, f = 17.469 kHz (a/δ = 2, mesh graded for δ(f)),
h = T/200, 3 periods. The tool evaluates the fundamental of the last period (discrete Fourier
sum over 200 samples).

## Derivation

**Continuous steady state** (Lammeraner & Štafl, *Eddy Currents*, ch. 4; the
`field2d/round-wire-skin` case): with k² = −jωμ0σ,

Z'(jω) = k·J0(ka)/(2π·a·σ·J1(ka)) + jω·μ0/(2π)·ln(b/a) = 6.9405 mΩ/m + j·55.3246 mΩ/m.

**Backward Euler steady state.** For a sampled sine the time-stepped equations have the exact
periodic solution Â·e^(jωkh) with jω replaced by s_h = (1 − e^(−jωh))/h in the field equation
and in dψ/dt (the BE transfer function). The space-continuous solution is the same Bessel
formula with k² = −s_h·μ0σ:

Z'(s_h) = 7.7916 mΩ/m + j·55.2795 mΩ/m.

Re(s_h) = (1 − cos ωh)/h ≈ ω²h/2 > 0 adds a numerical damping term Re(s_h)·L' to the resistance:
the fundamental R' of a BE run is biased by ≈ π·X'/(N·R') = +12 % at N = 200 steps per period
(+33 % at a/δ = 5), while ωL' moves by only −0.08 %. Matching Re Z'(jω) within 2 % from v/i
needs Richardson extrapolation in h (done in `crates/jouleon-fem2d/tests/f5_verification.rs`)
or N ≳ 2500; the tool runs one h. The mean ohmic loss is not affected in this way: the loss is
½·∫|Ĵ|²/σ dA of the s_h solution, Ĵ(r) = Î·k·J0(kr)/(2π·a·J1(ka)), evaluated by quadrature:
P̄ = 6.9232 mW (vs. ½·Re Z'(jω)·l_z·Î² = 6.9405 mW, −0.25 %).

Expected values:

- `fundamental/x_ohm_per_m` = Im Z'(jω) = 55.3246 mΩ/m and `l_h_per_m` = Im Z'(jω)/ω (the
  continuous Bessel solution; issue #181 tolerance 2 %),
- `fundamental/r_ohm_per_m` = Re Z'(s_h) = 7.7916 mΩ/m (closed form of the time-discrete
  problem; mesh error only),
- `p_mean_w` = l_z·½·∫|Ĵ(s_h)|²/σ dA = 6.9232 mW,
- `fundamental/i_peak_a` = 2 A (DFT of the prescribed current, exact).

## Tolerance

ωL', L': rel 2 % (issue #181). R'(s_h) and P̄: rel 1 % (mesh error at the template's skin-depth
graded mesh; `field2d/round-wire-skin` meets 1 % with the same F3 mesh). The start-up transient
(slowest zero-net-current mode τ = μ0σa²/j₁,₁² = 5.0 µs, J1 zero 3.832) has decayed to
< e⁻²² over the first two periods (T = 57 µs; a/δ = 5: three periods of 9.2 µs, < e⁻⁵).

Achieved (release, V12-VER-01):

| Case | ωL' | R' vs Z'(s_h) | P̄ vs P(s_h) | R' vs Re Z'(jω) (not checked) | P̄ vs ½Re Z'(jω)Î²l_z |
|------|-----|---------------|-------------|-------------------------------|----------------------|
| a/δ = 2 | −0.16 % | +0.02 % | +0.03 % | +12.3 % | −0.22 % |
| a/δ = 5 | −0.13 % | −0.02 % | −0.003 % | +33.4 % | −0.68 % |

## Oracle

`oracle.py` evaluates Z'(s) with complex Bessel functions (SciPy), asserts that Z'(jω) equals the
shared `round_wire_z` closed form (1e-12) and that the loss quadrature reproduces ½·Re Z'(jω)
at s = jω (energy theorem, 1e-9), then evaluates the s_h values.

## R' from the mean loss (added after the physics review)

`fundamental/r_loss_ohm_per_m` = 2·P̄/(Î²·l_z) is checked against Re Z'(jω) = 6.9405 mΩ/m of the
Bessel solution (closed form above) within 1 %. The mean loss converges at O(h) without the
numerical damping Re(s_h)·L' that the fundamental V/I contains (P̄ is −0.25 % at a/δ = 2 and
−0.68 % at a/δ = 5 with 200 steps per period, see the table above), so this is the R' to quote
from a single run. The oracle computes it as 2·P̄/Î² of the Bessel solution at s = jω (equal to
Re Z'(jω) by the energy theorem it asserts); the stored value agrees to rounding (≤ 2e-15).
