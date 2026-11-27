# Mutual inductance of two coaxial coils (F2 axisymmetric)

Status **`pending`** (task P5-VER-01): `jouleon-fem2d` does not exist yet. Tool and field names are proposals, see [../README.md](../README.md#tool-and-field-names-are-proposals); renaming is allowed, changing inputs or values is not. Implementing task: P5-FEM-03 or P5-FEM-06 (axisymmetric formulation).

## Proposed tool interface

`field2d_extract_rl`, `formulation: "axisymmetric"`, `template: "coaxial_coils"`, `coils`: list of
`{r_min, r_max, z_min, z_max (m), turns}`, each a stranded winding with uniform current density;
`frequencies: [0.0]`. Open space (air everywhere). Result `results[0].l_matrix_h` (H), the
inductance matrix of the coils; this case checks the off-diagonal entries.

## Input

Coil 1: 10 turns, r 10–12 mm, z −1…1 mm. Coil 2: 5 turns, r 14–16 mm, z 4–6 mm.

## Derivation

Two coaxial circular filaments of radii r1, r2 at axial distance Δz (Maxwell; Grover,
*Inductance Calculations*, 1946, eq. 77; Smythe, *Static and Dynamic Electricity*, §7.10):

M_f = μ0·√(r1·r2)·[(2/k − k)·K(k) − (2/k)·E(k)], k² = 4·r1·r2/((r1 + r2)² + Δz²),

K, E the complete elliptic integrals. With uniform current density the flux linkage of a stranded
coil is the area average, so for two coils

M = N1·N2 · (1/(A1·A2)) ∬∬ M_f(r1, r2, z2 − z1) dA1 dA2 = 7.1839343e-7 H.

The sections do not overlap, so the integrand is smooth: 8-point Gauss–Legendre per dimension
(case value) and 12 points (oracle) agree to 1e-12. Filaments at the section centres give
7.166e-7 H (−0.25 %), the expected size of the finite-section correction.

## Tolerance

rel 1 %: static FEM (0.5 %) plus truncation of the open domain. The template must put the outer
boundary far enough (the far field is a magnetic dipole, A_φ ~ 1/R²; a boundary at many coil
sizes keeps the truncation error well below the tolerance, an estimate, not computed here) or use an open-boundary technique (Kelvin transformation).
In the axisymmetric weak form the weighting with r (or 1/r for r·A_φ) is where bugs live: a wrong
weight gives errors of tens of percent, far outside the tolerance.

## Oracle

`oracle.py` evaluates M_f by the Neumann double-loop integral
M_f = μ0·r1·r2/2·∫₀^{2π} cos φ/√(r1² + r2² − 2·r1·r2·cos φ + Δz²) dφ (no elliptic integrals),
averages with 12-point Gauss–Legendre, and asserts the elliptic form and the filament estimate.
