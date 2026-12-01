# Solid round wire with a sinusoidal current at a/δ = 5 (F5 vs. the Bessel solution)

Status **`active`**, **slow** (≈ 6 s in a release build). V12-VER-01, issue #186. Same model,
derivation, expected quantities and tolerances as
[`f5-round-wire-sine-vs-bessel`](../f5-round-wire-sine-vs-bessel/README.md) (a/δ = 2); see there.

## Input

Copper wire a = 1 mm with the coaxial return at 10 mm, l_z = 0.5 m, i = 2 A·sin(ωt),
f = 109.18 kHz (a/δ = 5), h = T/200, 4 periods (start-up mode τ = 5.0 µs, the last period
starts at 27.5 µs ≈ 5.5τ).

## Values

- Z'(jω) = 15.1917 mΩ/m + j·329.513 mΩ/m (Bessel); `x_ohm_per_m` = 329.513 mΩ/m, rel 2 %,
- Z'(s_h) = 20.2621 mΩ/m + j·329.353 mΩ/m; `r_ohm_per_m` = 20.2621 mΩ/m, rel 1 % (the BE bias
  of R' against Re Z'(jω) is +33 % here),
- P̄(s_h) = 15.0882 mW (½·Re Z'(jω)·l_z·Î² = 15.1917 mW); `p_mean_w`, rel 1 %.

Achieved (release, 9834 triangles, 800 steps, V12-VER-01): ωL' −0.13 %, R' −0.02 %,
P̄ −0.003 %.

## Oracle

`oracle.py` (same as the a/δ = 2 case).

## R' from the mean loss (added after the physics review)

`fundamental/r_loss_ohm_per_m` = 2·P̄/(Î²·l_z) is checked against Re Z'(jω) = 15.1917 mΩ/m of the
Bessel solution (closed form above) within 1 %. The mean loss converges at O(h) without the
numerical damping Re(s_h)·L' that the fundamental V/I contains (P̄ is −0.25 % at a/δ = 2 and
−0.68 % at a/δ = 5 with 200 steps per period, see the table above), so this is the R' to quote
from a single run. The oracle computes it as 2·P̄/Î² of the Bessel solution at s = jω (equal to
Re Z'(jω) by the energy theorem it asserts); the stored value agrees to rounding (≤ 2e-15).
