# Implementation instructions: `jouleon-fem2d`

Role: `fem2d`. Owned paths: `crates/jouleon-fem2d/**` (crate does not exist yet; task P5-FEM-00
creates it and adds it to the workspace).
Background: [strategy §6](../../strategy.md#6-elektrodynamische-feldsimulation-in-2d).

## Purpose

2D finite-element field solver. Focus (set by Lukas): **magnetic field of coils and conductors**
(L, mutual L, skin and proximity effect, eddy currents, R_ac(f)) and **capacitance on PCBs and
between conductors** (capacitance matrix, field strength). 3D is out of scope.

## Architecture

```
geometry  ──▶  mesh  ──▶  assemble (formulation + materials + BCs)  ──▶  solve  ──▶  post
(regions,      (CDT,       F1 current flow, F2 magnetostatic,            (faer      (R, L, C matrix,
 templates,     refine)    F3 time-harmonic, F4 electrostatic)            sparse)    losses, fields)
 DXF import)
```

| Module | Content |
|--------|---------|
| `geometry` | Polygons with region ids, material per region, boundary tags; `Planar { length_z }` and `Axisymmetric` |
| `templates` | Parametric generators: round/foil winding in a core window, air coil, toroid, busbar, litz bundle, PCB stack-up (traces, planes, prepreg/core ε_r), microstrip, switch node over heat sink |
| `mesh` | Constrained Delaunay (`spade`), quality refinement (min angle), size field from skin depth δ = √(2/(ωμσ)) (at least 2–3 elements per δ in conductors) |
| `fe` | P1 triangles (P2 later): shape functions, element matrices, axisymmetric weighting |
| `formulation` | F1–F4 (then F5, F6), each as one assembler on the same mesh and DOF map |
| `circuit` | Conductor constraints: imposed total current per conductor (Lagrange multiplier or voltage-driven with circuit equation) |
| `solve` | `faer` sparse LU / Cholesky, real and complex (`c64`) |
| `post` | Flux linkage → L matrix; ohmic loss integral → R_ac; charge → C matrix (energy method as cross-check); field values at points; B-H Newton residuals |
| `io` | Mesh/result export for the app (vertex + triangle arrays + scalar per vertex/element), Gmsh `.msh` v4 read/write (file format only) |

## Order of work

1. P5-FEM-00: crate skeleton, geometry types, mesh from a polygon set (unit square, circle).
2. P5-FEM-01: P1 assembly + Laplace solve, verified with a manufactured solution and O(h²) L2
   convergence.
3. P5-FEM-02: F4 electrostatics + C matrix (coax, parallel plate) → first user value.
4. P5-FEM-03: F2 magnetostatics, linear materials, current-driven conductors (coax L, toroid L).
5. P5-FEM-04: F3 time-harmonic, complex solve, R_ac(f) (round wire Bessel, conductor in slot).
6. P5-FEM-05: templates for windings, busbar, PCB stack-up; δ-based mesh refinement.
7. P5-FEM-06: nonlinear B-H (Newton with damping), axisymmetric formulation.
8. Later: F5 transient, F6 heat conduction, coupling to the network solver.

## Rules

- **Same rules as `jouleon-core`:** no I/O in the solver path (the `io` module only converts
  in-memory data; reading files is done by the caller through `jouleon-io` or the CLI), SI units
  internally (geometry in m, not mm), deterministic results, errors instead of NaN.
- **Licences:** no Triangle, no linking of Gmsh/GetDP/Elmer (GPL). FEMM/Elmer/GetDP results may be
  used as *reference numbers* in tests, stored as plain values with the model description.
- **Complex numbers:** `num-complex::Complex64` / `faer::c64`, phasors as peak values. State this
  in doc comments: losses from peak phasors carry the factor ½.
- **Axisymmetric:** document the formulation (A_φ vs. r·A_φ) and the weighting; most bugs live
  here. Verify every axisymmetric feature against a closed form.
- **Performance budget:** a template model with 20 000 elements solves (F3, one frequency) in under
  1 s on a laptop in release mode. Add a `#[ignore]` benchmark test that prints the time.
- **Mesh independence is part of the result.** Extraction functions return the value and an error
  estimate (from a refinement step or the estimator) when asked.

## Verification (minimum per formulation)

| Formulation | Closed-form check | Tolerance at default mesh |
|-------------|-------------------|---------------------------|
| P1 Laplace | manufactured solution, convergence order L2 ≈ 2, energy ≈ 1 | order within ±0.2 |
| F4 | coax C' = 2πε/ln(b/a); parallel plate with periodic sides C = εA/d | 0.5 % |
| F2 | coax L' = μ0/(2π)·ln(b/a) (outer field) + μ0/(8π) (inner, solid conductor); toroid L = μN²h/(2π)·ln(r2/r1) | 0.5 % |
| F3 | round wire Z'(ω) with Bessel functions; single conductor in slot R_ac/R_dc = ξ·(sinh 2ξ + sin 2ξ)/(cosh 2ξ − cos 2ξ), ξ = h/δ | 1 % up to h/δ = 10 |
| F1 | R = l/(σA) for a straight bar; current crowding at a bend vs. reference solver | 0.1 % / 2 % |

Details and further cases: [physics-validation.md](../verification/physics-validation.md#2d-field-cases).

## Done means

As for `jouleon-core`, plus: each extraction function has a convergence test (value approaches the
closed form when the mesh is refined, at the expected order).
