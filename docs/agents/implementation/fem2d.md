# Implementation instructions: `jouleon-fem2d`

Role: `fem2d`. Owned paths: the repository [jouleon/jouleon-fem2d](https://github.com/jouleon/jouleon-fem2d)
(formerly `crates/jouleon-fem2d/**`, moved out in R3, #322; paths below are relative to its root).
Tools that call it live in `src/tools.rs` of the repo jouleon-ai (role `interfaces`, or an
additive change named in a cross-repo task).
Background: [strategy §6](../../strategy.md#6-electrodynamic-field-simulation-in-2d).

## Purpose

2D finite-element field solver. Focus (set by Lukas): **magnetic field of coils and conductors**
(L, mutual L, skin and proximity effect, eddy currents, R_ac(f)) and **capacitance on PCBs and
between conductors** (capacitance matrix, field strength). 3D is out of scope.

## Architecture

```
geometry  ──▶  mesh  ──▶  assemble (formulation + materials + BCs)  ──▶  solve  ──▶  post
(regions,      (CDT,       F1 current flow, F2 magnetostatic,            (own CSR,  (R, L, C matrix,
 templates,     refine)    F3 time-harmonic, F4 electrostatic)            PCG/COCG)  losses, fields)
 DXF import)
```

Status after P5-FEM-04 / P5-AI-05 (PR #71): `geometry`, `mesh`, `fe`, `sparse`, `poisson`,
`electrostatics` (F4), `magnetostatics` (F2), `eddy` (F3), `templates`, `verification` and
`constants` exist; F1, axisymmetric, `circuit` as a separate module, nonlinear B-H and `io` do not
yet. Modules are named as in the crate (`sparse` is the `solve` row below).

| Module | Content |
|--------|---------|
| `geometry` | Polygons with region ids, material per region, boundary tags; `Planar { length_z }` and `Axisymmetric` |
| `templates` | Parametric generators: round/foil winding in a core window, air coil, toroid, busbar, litz bundle, PCB stack-up (traces, planes, prepreg/core ε_r), microstrip, switch node over heat sink |
| `mesh` | Constrained Delaunay (`spade`), quality refinement (min angle), size field from skin depth δ = √(2/(ωμσ)) (at least 2–3 elements per δ in conductors) |
| `fe` | P1 triangles (P2 later): shape functions, element matrices, axisymmetric weighting |
| `formulation` | F1–F4 (then F5, F6), each as one assembler on the same mesh and DOF map |
| `circuit` | Conductor constraints: imposed total current per conductor (Lagrange multiplier or voltage-driven with circuit equation) |
| `sparse`, `direct` (solve) | Own CSR matrices and own direct solver, no dependency: nested dissection and a multifrontal LDLᵀ factorisation for the real SPD systems (Laplace, F2, F4, F5, thermal) and the complex symmetric systems K + jω·M of F3; one factorisation serves all right-hand sides and time steps with the same matrix, one analysis all matrices with the same pattern. Above a memory limit (256 MB, 48 MB on Android and in the browser): CG and COCG with an IC(0) preconditioner. Phasors as `num_complex::Complex64`. `faer` is not used |
| `post` | Flux linkage → L matrix; ohmic loss integral → R_ac; charge → C matrix (energy method as cross-check); field values at points; B-H Newton residuals |
| `io` | Mesh/result export for the app (vertex + triangle arrays + scalar per vertex/element), Gmsh `.msh` v4 read/write (file format only) |

## Order of work

Issue and PR numbers in brackets; the backlog (`docs/agents/tasks/backlog.md`) has the current
state.

1. P5-FEM-00 (done, #18 / PR #54): crate skeleton, geometry types, CDT mesh of polygon sets.
2. P5-FEM-01 (done, #24 / PR #59): P1 assembly + Laplace solve, manufactured solution, O(h²) L2
   convergence.
3. P5-FEM-02 (done, #28 / PR #65): F4 electrostatics + C matrix (coax, concentric shells, parallel
   plate).
4. P5-FEM-03 (done, #29 / PR #66): F2 magnetostatics, linear materials, current-driven
   conductors (coax L, toroid top view).
5. P5-FEM-04 (done, #31 / PR #70): F3 time-harmonic, COCG solve, R_ac(f) (round wire, tube,
   conductor in slot, two wires).
6. P5-FEM-05 (in progress, #72): one circle-preserving uniform refinement path for all templates.
7. P5-FEM-06 (blocked on #72, #74): axisymmetric magnetostatics, mutual inductance of coaxial
   coils.
8. P5-FEM-07 (blocked on #72, #75): F1 current flow, microstrip capacitance (open domain).
9. Later: templates for windings, busbar, PCB stack-up; δ-based mesh refinement; nonlinear B-H
   (Newton with damping); F5 transient, F6 heat conduction, coupling to the network solver.

## Rules

- **Same rules as `jouleon-core`:** no I/O in the solver path (the `io` module only converts
  in-memory data; reading files is done by the caller through `jouleon-io` or the CLI), SI units
  internally (geometry in m, not mm), deterministic results, errors instead of NaN.
- **Licences:** no Triangle, no linking of Gmsh/GetDP/Elmer (GPL). FEMM/Elmer/GetDP results may be
  used as *reference numbers* in tests, stored as plain values with the model description.
- **Complex numbers:** `num_complex::Complex64`, phasors as peak values. State this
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
