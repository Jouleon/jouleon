# Busbar AC resistance and inductance

Status **`active`** (BETA-VER-01, #148). Tool `field2d_extract_rl`, template `busbar`.

## Input

Copper bar w = 10 mm × t = 2 mm (σ = 5.8·10⁷ S/m, μ_r = 1), centred in a coaxial thin return
circle of radius R = 50 mm with A_z = 0 (template convention), I = 1 A loop current.
f = 0, 1 kHz, 10 kHz, 100 kHz: δ = 2.09, 0.661, 0.209 mm, t/δ = 0.96, 3.03, 9.57 (w/δ up to
48). Same geometry as the fem2d test `busbar_dc_closed_forms_and_convergence`.

## Reference values

There is no closed form for R_ac of a rectangle and no FEMM/Elmer in CI. The reference is an
**independent numerical method**, not a second FEM: a volume integral equation (VIE) for the
current density J_z in the bar (PEEC-like), [`busbar_vie.py`](busbar_vie.py).

- Disc Green's function with the return circle as Dirichlet boundary (image method):
  G(r, r') = −(1/2π)·[ln|r − r'| − ln(|r'|·|r − r'*|/R)], r'* = R²r'/|r'|²; G = 0 on |r| = R
  because |r'|·|r − r'*| = R·|r − r'| there.
- In the bar J/σ + jω·μ0∫G·J dA' = E (uniform), ∫J dA = I; Z' = E/I = R' + jωL'.
- J piecewise constant on a tensor grid graded towards the surfaces (fixed sinh map, so every
  refinement halves all cells); collocation at the cell centres; the ln|r − r'| part is
  integrated exactly over each cell (closed-form antiderivative, checked against `dblquad`
  to 1e-10), the smooth image part by 3×3 Gauss. Quarter symmetry.
- Grids 24×8, 48×16, 96×32 quarter cells. Observed order 1.98 … 2.09 for every value, then
  Richardson (order 2). A second, different grading (β = 5, 3 instead of 3, 2) gives the same
  Richardson values within 2.2e-6 (R' at 10 kHz) and 1e-6 (R' at 100 kHz). The remaining
  uncertainty of the stored values is ≤ 1e-5.
- DC: R' = 1/(σ·w·t) (exact) and L' = μ0/(2π)·(ln R − ln g), g the geometric mean distance of
  the rectangle from itself (Grover, *Inductance Calculations*, 1946, ch. 3; exact for a
  uniform current up to the quadrupole term of the return circle, ~1e-6 here). The VIE with a
  uniform J gives the same L' within 1.2e-6 (asserted ≤ 1e-4), which checks the kernel and
  the image term independently of the AC solve.

| f | R' (Ω/m) | F_R | L' (H/m) |
|---|----------|-----|----------|
| 0 | 8.620690e-4 | 1 | 5.849251e-7 |
| 1 kHz | 9.106705e-4 | 1.056378 | 5.820136e-7 |
| 10 kHz | 1.601721e-3 | 1.857997 | 5.622705e-7 |
| 100 kHz | 4.857791e-3 | 5.635037 | 5.476326e-7 |

Plausibility: at 10 kHz the infinitely wide strip (1D, current on both faces, ξ = t/(2δ) =
1.51) has F_R = 1.39; the finite bar is higher because of edge crowding. At 100 kHz the
current flows in a skin layer of the perimeter 2(w + t) = 24 mm: R_s/perimeter =
1/(σδ·0.024) = 3.43 mΩ/m, F_R ≈ 3.98; corner crowding raises it to 5.64.

## Tolerance

FEM eddy current at the default mesh: rel 1 % up to h/δ = 10 (physics-validation.md); DC
(static F2) rel 0.5 %. The reference uncertainty (≤ 1e-5) is negligible against that.
At the time of writing the default mesh is within: R' −0.05 %, +0.06 %, +0.50 % and L'
−0.19 %, −0.13 %, −0.13 % at 1, 10, 100 kHz; DC L' −0.21 %.

A FEMM run of the same geometry (Lukas, outside CI) would add a third, commercial-grade
check; it is not needed for this case.

## Oracle

`oracle.py` recomputes every value with the VIE (three grids, order check, Richardson) and
the DC closed forms; about 40 s. Agreement with the case: ≤ 3e-12 relative (values rounded to
9 digits).
