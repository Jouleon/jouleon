# DC limit: F3 at ω → 0 equals the static solution

Status **`active`** since P5-FEM-04 / P5-AI-04: the tool `field2d_extract_rl` runs `jouleon_fem2d::templates::tube` at f = 0 and 1 Hz with the same formulation (F3 planar, P1, A_z with an imposed total current per solid conductor, complex COCG solve, skin-depth graded mesh). Written as `pending` in P5-VER-01. The same-mesh consistency (1e-6) is the unit test `tube_dc_limit_equals_static_solution` in `crates/jouleon-fem2d/tests/eddy_verification.rs`, which also compares f = 0 with F2.

## Proposed tool interface

`field2d_extract_rl`, `template: "tube"`, `geometry`: `r_inner`, `r_outer` (copper tube),
`r_return` (coaxial return, A = 0); `materials`; `frequencies: [0.0, 1.0]`. f = 0 runs the static
path (F2 for L, uniform DC current density for R), f = 1 Hz runs F3. Result `results[0]` and
`results[1]`: `r_ohm_per_m`, `l_h_per_m`.

## Input

Copper tube 2–3 mm, return at 10 mm. At 1 Hz δ = 66.1 mm, wall thickness/δ = 0.015 and
r_outer/δ = 0.045, so the AC correction of R' is ~4e-9 relative (oracle).

## Derivation

DC: uniform J in the wall. R' = 1/(σπ(r_o² − r_i²)) = 1.0976203e-3 Ω/m.
H(r) = I·(r² − r_i²)/((r_o² − r_i²)·2πr) in the wall, I/(2πr) up to the return:

L' = μ0/(2π)·[r_i⁴·ln(r_o/r_i)/(r_o² − r_i²)² − (3r_i² − r_o²)/(4(r_o² − r_i²))] + μ0/(2π)·ln(r_ret/r_o)
   = 2.18995e-8 + 2.407946e-7 = 2.6269409e-7 H/m.

Both entries have the same expected values. The hole (no current, no field) also checks that the
F3 assembly does not put eddy currents into a non-conducting region.

## Tolerance

rel 0.5 % for both entries against the closed form (static FEM, default mesh). The sharper
consistency requirement of the catalogue — F3 at 1 Hz equals F2/F1 **on the same mesh** to about
1e-6 — cannot be expressed in the case format (expected values are fixed numbers, not references
to other result fields). It belongs in a unit test in `jouleon-fem2d` (request in the PR) or in a
future runner extension.

## Oracle

`oracle.py`: f = 0 from the energy integral of H(r) by quadrature; f = 1 Hz from the tube diffusion
ODE (J'(r_i) = 0, shot outwards). Agreement with the closed form: 3.8e-9 (R', the physical AC
correction) and 1e-10 (L').
