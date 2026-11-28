# Conductor in a slot (F3 planar)

Status **`active`** since P5-FEM-04 / P5-AI-04: the tool `field2d_extract_rl` runs `jouleon_fem2d::templates::slot_conductor` (natural ∂A/∂n = 0 on the iron walls, A = 0 on the slot opening; F3 planar, P1, A_z with an imposed total current per solid conductor, complex COCG solve, skin-depth graded mesh). Written as `pending` in P5-VER-01.

## Proposed tool interface

`field2d_extract_rl`, `template: "slot_conductor"`, `geometry`: `height` h, `width` b (the
conductor fills the slot width); `materials.sigma`, `mu_r`, `iron: "ideal"` (μ → ∞: homogeneous
Neumann ∂A/∂n = 0 on the slot bottom and sides, i.e. tangential H = 0); `frequencies`. The slot
opening is at the top of the conductor, where Ampère gives H_x = I/b. Result `results[k]`:
`r_ohm_per_m`, `l_h_per_m` (internal, from the energy in the conductor).

## Input

Copper, h = 10 mm, b = 5 mm, f = 50, 200, 1000, 4000 Hz: ξ = h/δ = 1.070, 2.140, 4.785, 9.570.

## Derivation

With ideal iron walls and a conductor filling the slot width, the field is one-dimensional:
H = H_x(y), J = J_z(y), H'' = jωμ0σ·H, with H(0) = 0 at the slot bottom and H(h) = I/b. So
H = (I/b)·sinh(κy)/sinh(κh), κ = (1 + j)/δ, J = dH/dy, and the impedance per unit length is

Z' = E_z(h)/I = κ·coth(κh)/(σ·b).

Its real and imaginary parts give Field's factors (Field 1905; Lammeraner & Štafl, *Eddy Currents*,
1964, ch. 2), ξ = h/δ:

R_ac/R_dc = ξ·(sinh 2ξ + sin 2ξ)/(cosh 2ξ − cos 2ξ),  R'_dc = 1/(σbh) = 3.448276e-4 Ω/m,
X_ac/X_dc = 3/(2ξ)·(sinh 2ξ − sin 2ξ)/(cosh 2ξ − cos 2ξ), L'_dc = μ0·h/(3b) = 8.377580e-7 H/m.

| f | ξ | R_ac/R_dc | L_ac/L_dc | R' (Ω/m) | L' (H/m) |
|---|---|-----------|-----------|----------|----------|
| 50 Hz | 1.070 | 1.11099 | 0.96838 | 3.830994e-4 | 8.112720e-7 |
| 200 Hz | 2.140 | 2.06146 | 0.71005 | 7.108471e-4 | 5.948534e-7 |
| 1 kHz | 4.785 | 4.78437 | 0.31343 | 1.649784e-3 | 2.625819e-7 |
| 4 kHz | 9.570 | 9.57026 | 0.15674 | 3.300091e-3 | 1.313064e-7 |

## Tolerance

rel 1 % (FEM eddy current up to h/δ = 10). The geometry is exact (rectangles), so the error is the
resolution of the exponential current layer: at ξ = 9.6 the current falls by e per 1.04 mm.
If the template models the iron with a finite μ_r instead of the Neumann condition, the result
differs from the formula by an amount that depends on μ_r and the iron geometry; such a model is a
different case and must not be compared with these values.

## Oracle

`oracle.py` solves H'' = jωμ0σ·H by shooting (linear ODE, DOP853) without hyperbolic functions and
asserts the closed form and Field's factors to 1e-10.
