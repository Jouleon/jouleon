# Skin effect in a round wire (F3 planar)

Status **`active`** since P5-FEM-04 / P5-AI-04: the tool `field2d_extract_rl` runs `jouleon_fem2d::templates::round_wire` (F3 planar, P1, A_z with an imposed total current per solid conductor, complex COCG solve, skin-depth graded mesh). Written as `pending` in P5-VER-01.

## Proposed tool interface

`field2d_extract_rl`, `template: "round_wire"`, `geometry`: `radius` a, `r_return` b (coaxial
return: A = 0 on r = b, a perfect thin return conductor); `materials.sigma`, `mu_r`;
`frequencies` (Hz). The wire carries a total current I (peak phasor) imposed by a circuit
constraint. Result `results[k]`: `r_ohm_per_m` = 2P'/|I|², `l_h_per_m` = 4W'/|I|² (all energy
inside r = b).

## Input

Copper, a = 1 mm, b = 10 mm, f = 1, 10, 100, 400 kHz: δ = 2.09, 0.661, 0.209, 0.104 mm,
a/δ = 0.479, 1.51, 4.79, 9.57.

## Derivation

Inside the wire the current density obeys ∇²J = jωμ0σ·J (e^{jωt}, peak phasors), so
J(r) = J0(k·r)·const with k² = −jωμ0σ, k = (1 − j)/δ, δ = √(2/(ωμ0σ)). The internal impedance is
E_z(a)/I with I = 2π∫J·r dr = 2π·a·J1(ka)/k·const:

Z'_int(ω) = k·J0(ka)/(2π·a·σ·J1(ka)).

Outside the wire H = I/(2πr) at every frequency (circular symmetry), adding μ0/(2π)·ln(b/a) =
4.6051702e-7 H/m to L'. So R' = Re Z'_int, L' = Im Z'_int/ω + μ0/(2π)·ln(b/a). R'_dc = 1/(σπa²) =
5.48800e-3 Ω/m.

| f | a/δ | R'/R'_dc | L'_int (H/m) | R' (Ω/m) | L' (H/m) |
|---|-----|----------|--------------|----------|----------|
| 1 kHz | 0.479 | 1.00109 | 4.9973e-8 | 5.494091e-3 | 5.104897e-7 |
| 10 kHz | 1.51 | 1.10052 | 4.7505e-8 | 6.039784e-3 | 5.080219e-7 |
| 100 kHz | 4.79 | 2.66163 | 2.0683e-8 | 1.460731e-2 | 4.812002e-7 |
| 400 kHz | 9.57 | 5.04484 | 1.0425e-8 | 2.768661e-2 | 4.709423e-7 |

Limits (checked in the oracle): low f R'/R'_dc ≈ 1 + (a/δ)⁴/48 (1.00109 at 1 kHz), L'_int → μ0/(8π)
= 5e-8 H/m; high f R'/R'_dc ≈ a/(2δ) + 1/4 (5.035 vs. 5.045 at a/δ = 9.57).

## Tolerance

rel 1 % (physics-validation.md, "FEM eddy current up to h/δ = 10"). This needs at least 2–3
elements per δ in a surface layer of a few δ (fem2d.md mesh rule). At 1 kHz the AC part of R' is
only 0.1 %, so that point checks the low-frequency limit and the L' split rather than the skin
effect itself; the 100 kHz and 400 kHz points carry the skin-effect check.

## Oracle

`oracle.py` integrates the radial ODE J'' + J'/r − jωμ0σ·J = 0 from the axis (regular series start,
DOP853, rtol 1e-12) and takes Z' = (J(a)/σ)/I; no Bessel functions. Agreement with the Bessel form:
≤ 1.2e-13.
