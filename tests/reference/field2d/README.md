# 2D field reference cases (phase 5)

Reference cases for `jouleon-fem2d` (formulations F1–F4, see
[strategy §6](../../../docs/strategy.md) and
[physics-validation.md](../../../docs/agents/verification/physics-validation.md#2d-field-cases)).
Written test first, from the physics, before the implementation (task P5-VER-01, PR #53). A PR
that adds a tool switches the matching cases from `pending` to `active`; it may rename tools,
templates and fields and update `input` and the JSON pointers, but **never the physical inputs or
the expected values** (see [../README.md](../README.md)).

## Case status

State of `main` after PR #71. Cases marked slow run only in the release-mode
`jouleon check tests/reference` (CI and `scripts/check.sh`); the debug `cargo test` format-checks
them and reports them as skipped (see [reference-cases.md](../../../docs/agents/verification/reference-cases.md#slow-cases)).

| Case | Tool | Status | Slow | Activated by |
|------|------|--------|------|--------------|
| `laplace-manufactured` | `field2d_convergence` (problem form) | active | no | P5-AI-01 (#58, PR #59) |
| `coax-c` | `field2d_capacitance` | active | no | P5-AI-02 (#63, PR #65) |
| `plate-c` | `field2d_capacitance` | active | no | P5-AI-02 (#63, PR #65) |
| `plate-c-two-layer` | `field2d_capacitance` | active | no | P5-AI-02 (#63, PR #65) |
| `two-conductor-cmatrix` | `field2d_capacitance` | active | no | P5-AI-02 (#63, PR #65) |
| `coax-l` | `field2d_extract_rl` (f = 0) | active | no | P5-AI-03 (#64, PR #66) |
| `toroid-l` | `field2d_extract_rl` (f = 0) | active | no | P5-AI-03 (#64, PR #66) |
| `round-wire-skin` | `field2d_extract_rl` (f > 0) | active | no | P5-AI-04 (#68, PR #70) |
| `slot-conductor` | `field2d_extract_rl` (f > 0) | active | no | P5-AI-04 (#68, PR #70) |
| `dc-limit` | `field2d_extract_rl` (f = 0 and f > 0) | active | no | P5-AI-04 (#68, PR #70) |
| `proximity-two-wires` | `field2d_extract_rl` (f > 0) | active | **yes** | P5-AI-04 (#68, PR #70) |
| `mesh-convergence-coax-c` | `field2d_convergence` (mesh form) | active | **yes** | P5-AI-05 (#69, PR #71) |
| `mesh-convergence-coax-l` | `field2d_convergence` (mesh form) | active | **yes** | P5-AI-05 (#69, PR #71) |
| `mesh-convergence-round-wire` | `field2d_convergence` (mesh form) | active | **yes** | P5-AI-05 (#69, PR #71) |
| `bar-rdc` | `field2d_current_flow` (not yet implemented) | pending | no | P5-FEM-07 (#75) |
| `microstrip-c` | `field2d_capacitance`, template `microstrip` (not yet) | pending | no | P5-FEM-07 (#75) |
| `microstrip-c-narrow` | `field2d_capacitance`, template `microstrip` (not yet) | pending | no | P5-FEM-07 (#75) |
| `microstrip-c-wide` | `field2d_capacitance`, template `microstrip` (not yet) | pending | no | P5-FEM-07 (#75) |
| `coaxial-coils-m` | `field2d_extract_rl`, axisymmetric (not yet) | pending | no | P5-FEM-06 (#74) |

## Tools

Merged tools; the tool definition and full input schema is
[`crates/jouleon-ai/src/tools.rs`](../../../crates/jouleon-ai/src/tools.rs) (the MCP contract).

| Tool | Formulation | Input | Result fields used here |
|------|-------------|-------|-------------------------|
| `field2d_convergence` | P1 Laplace, or any field tool below | Problem form: `problem: "laplace_manufactured"`, `h` (m). Mesh form: `tool` (`field2d_capacitance` or `field2d_extract_rl`), `input` (that tool's input without `refinement`), `quantity` (JSON pointer into its result), `levels` (3–4); the tool is run with `refinement` 0 … levels − 1 (h halved exactly, circles re-sampled on the true curve) | Problem form: `l2_order`, `h1_order`. Mesh form: `observed_order`, `extrapolated` (Richardson) |
| `field2d_capacitance` | F4 planar | `template` (`coax`, `concentric_shells`, `parallel_plate`), `geometry`, `materials` (ε_r per region), `side_boundary`, `fineness`, `refinement` | `c_matrix_f_per_m` (Maxwell matrix, F/m, conductor order as in the template) |
| `field2d_extract_rl` | F2 (f = 0) / F3 (f > 0), planar | `template` (`coax`, `toroid_top_view` f = 0 only; `round_wire`, `tube`, `slot_conductor`, `two_wire` also f > 0), `geometry`, `materials` (`sigma` S/m, `mu_r`, `mu_r_core`, `iron`), `frequencies` (Hz), `fineness`, `refinement` | `results[k]`, one entry per frequency: `r_ohm_per_m`, `l_h_per_m` (per unit length), `l_h` (toroid, with length_z = core height) |

Still proposals (the pending cases use these names; the PR that implements them may rename):

| Tool or extension (proposal) | Formulation | Input | Result fields used here | Task |
|------------------------------|-------------|-------|-------------------------|------|
| `field2d_current_flow` | F1 planar (in-plane current, thickness = length_z) | `template`, `geometry`, `materials.sigma`, `current` (A) | `r_ohm`, `power_w` | P5-FEM-07 (#75) |
| `field2d_capacitance`, template `microstrip` | F4 planar, open domain | as above | `c_matrix_f_per_m`, `c_air_f_per_m`, `eps_eff`, `z0_ohm` | P5-FEM-07 (#75) |
| `field2d_extract_rl`, `"formulation": "axisymmetric"`, template `coaxial_coils` | F2 axisymmetric | as above | `l_matrix_h` (multi-coil, H) | P5-FEM-06 (#74) |

Conventions the cases rely on (please keep them when renaming):

- **SI units** in every input and output: lengths in m, σ in S/m, frequencies in Hz, C in F/m,
  L in H/m (planar) or H, R in Ω/m or Ω.
- **Phasors are peak values.** R from the time-averaged loss, R = 2P/|I|²; L from the
  time-averaged magnetic energy, L = 4W/|I|², which equals Im(Z)/ω.
- **f = 0** in `frequencies` means the static solution (F2 for L, uniform DC current density
  for R in a z-directed conductor).
- **Material constants are part of the input** (`sigma`, `eps_r`, `mu_r`), so no case depends on a
  library default. μ0 is the CODATA 2018 value 1.25663706212e-6 H/m (not 4π·1e-7; the relative
  difference is 5.5e-10), ε0 = 8.8541878128e-12 F/m, copper σ = 5.8e7 S/m.
- **Templates and boundaries** are named in each case README: where the domain ends, which
  boundary is Dirichlet (A = 0, φ = 0) or Neumann, and which conductors carry which current.
  Open-space cases (`coaxial-coils-m`, `proximity-two-wires`, `microstrip-*`) need a domain large
  enough, or an open-boundary technique, that the truncation error stays well inside the tolerance.
- **Default mesh.** Tolerances are for the tool's default mesh. Curved boundaries must be
  re-sampled on the true curve when the mesh is refined, otherwise the result converges to the
  polygon, not the circle (this matters for the `mesh-convergence-*` cases).

## Tolerances

| Kind | Tolerance | Cases |
|------|-----------|-------|
| P1 reproduces the exact solution (linear potential) | rel 1e-8 (sparse solver rounding) | `bar-rdc`, `plate-c`, `plate-c-two-layer` |
| Static FEM vs. closed form, default mesh | rel 0.5 % | `coax-c`, `two-conductor-cmatrix`, `coax-l`, `toroid-l`, `dc-limit` |
| Eddy current up to a/δ ≈ 10, or open domain | rel 1 % | `round-wire-skin`, `slot-conductor`, `proximity-two-wires`, `coaxial-coils-m` |
| Literature approximation formula | rel 2 % | `microstrip-*` (Hammerstad–Jensen 0.2 % plus edge singularity and domain truncation) |
| Convergence order (P1) | abs 0.2 | `laplace-manufactured`, `mesh-convergence-*` |
| Richardson-extrapolated value | rel 0.1 % | `mesh-convergence-*` |

## Oracles

Every case has an `oracle.py` that recomputes the expected values by a route other than the
README's closed form, and asserts the closed form as a self-check (contract as in
[`tests/oracle/README.md`](../../oracle/README.md); `python3 tests/oracle/run_all.py` runs them).
Shared code is in [`field2d_oracle.py`](field2d_oracle.py):

| Route | Used by |
|-------|---------|
| Radial diffusion ODE (`solve_ivp`, no Bessel functions) | `round-wire-skin`, `dc-limit` |
| 1D diffusion ODE by shooting (no hyperbolic functions) | `slot-conductor` |
| Quadrature of Ampère's H(r) for the magnetic energy | `coax-l`, `toroid-l`, `dc-limit` |
| Quadrature of series shells / layers | `coax-c`, `plate-c*`, `two-conductor-cmatrix` |
| Cell-network (finite-volume) potential solve | `bar-rdc` |
| Spectral-domain Galerkin method of moments | `microstrip-*` (agrees with H-J to ≤ 0.12 %) |
| Neumann double-loop integral, Gauss–Legendre averaging | `coaxial-coils-m` |
| Multipole/Bessel series of two round wires | `proximity-two-wires` (the reference itself) |
| Own small P1 FEM on structured meshes (SciPy sparse) | `laplace-manufactured`, `mesh-convergence-*` |

## Model notes for the implementer

- `toroid-l` is modelled **planar (top view)**, not axisymmetric: the toroid's winding current
  flows in the r-z plane and its field is B_φ, which an A_φ axisymmetric formulation cannot
  represent. The axisymmetric F2 check is `coaxial-coils-m` instead. See the case READMEs.
- `two-conductor-cmatrix` uses concentric conductors so that the Maxwell matrix has a closed form;
  the matrix properties of the catalogue (symmetry, signs, row sums) follow from it.
- `proximity-two-wires` uses an exact series solution instead of stored FEMM numbers (no FEMM run
  was available; the series is exact to rounding and needs no licence question).
