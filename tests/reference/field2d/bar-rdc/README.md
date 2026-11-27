# DC resistance of a straight bar (F1)

Status **`pending`** (task P5-VER-01): `jouleon-fem2d` does not exist yet. Tool and field names are proposals, see [../README.md](../README.md#tool-and-field-names-are-proposals); renaming is allowed, changing inputs or values is not. Implementing task: the first F1 task (F1 "falls out" of the P5-FEM-01 assembly).

## Proposed tool interface

`field2d_current_flow`, `template: "bar"`, `geometry`: `length` (m, in-plane, current direction),
`width` (m, in-plane), `thickness` (m, the planar length_z); `materials.sigma` (S/m); `current`
(A). The two end faces are equipotential electrodes (Dirichlet φ), the long sides are insulating
(homogeneous Neumann). Result: `r_ohm` (Ω), `power_w` (W) at the given current.

## Input

Copper bar 100 mm × 10 mm × 2 mm, σ = 5.8e7 S/m, I = 100 A.

## Derivation

∇·(σ∇φ) = 0 with φ = V on x = 0, φ = 0 on x = l and ∂φ/∂n = 0 on the sides has the exact solution
φ = V·(1 − x/l): uniform field E = V/l, current I = σ·(V/l)·w·t, so

R = l/(σ·w·t) = 0.1/(5.8e7 · 0.01 · 0.002) = 8.6206897e-5 Ω,
P = I²·R = 100² · 8.6206897e-5 = 0.86206897 W.

## Tolerance

rel 1e-8. The exact potential is linear, so P1 elements reproduce it exactly on any mesh; what
remains is the rounding of the sparse direct solve (condition number of a few 1e3…1e5 for a
default mesh, times machine epsilon). A larger deviation means a bug (wrong electrode handling,
wrong thickness scaling), not discretisation error.

## Oracle

`oracle.py` solves the potential on a 40 × 7 cell network (finite volumes, half-cell conductance to
the electrodes) and takes R = V/I from the electrode current. Agreement with the closed form:
2e-16 relative.
