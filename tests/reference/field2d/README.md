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
| `bar-rdc` | `field2d_current_flow`, template `bar` | active | no | P5-FEM-07 (#75, PR #78) |
| `microstrip-c` | `field2d_capacitance`, template `microstrip` | active | no | P5-FEM-07 (#75, PR #78) |
| `microstrip-c-narrow` | `field2d_capacitance`, template `microstrip` | active | no | P5-FEM-07 (#75, PR #78) |
| `microstrip-c-wide` | `field2d_capacitance`, template `microstrip` | active | no | P5-FEM-07 (#75, PR #78) |
| `coaxial-coils-m` | `field2d_extract_rl`, `formulation: "axisymmetric"` | active | no | P5-FEM-06 (#74, PR #79) |
| `f6-cylinder-uniform-q` | `field2d_thermal`, template `custom` | active | no | V12-VER-01 (#186) |
| `f6-wire-insulation-convection` | `field2d_thermal`, template `insulated_round_wire` | active | no | V12-VER-01 (#186) |
| `f6-slab` | `field2d_thermal`, template `msh` (Gmsh 2.2 text) | active | no | V12-VER-01 (#186) |
| `f6-sigma-t-fixed-point` | `field2d_thermal`, `current_rms` + `alpha` (DC σ(T)) | active | no | V12-VER-01 (#186) |
| `f5-rl-step-stranded` | `field2d_transient`, `stranded_coax_loop`, `voltage_step` | active | **yes** | V12-VER-01 (#186) |
| `f5-round-wire-sine-vs-bessel` | `field2d_transient`, `solid_round_wire`, sine, a/δ = 2 | active | **yes** | V12-VER-01 (#186) |
| `f5-round-wire-sine-vs-bessel-x5` | same, a/δ = 5 | active | **yes** | V12-VER-01 (#186) |
| `custom-coax-l` | `field2d_extract_rl`, template `custom` (f = 0) | active | no | V12-VER-01 (#186) |
| `custom-coax-c` | `field2d_capacitance`, template `custom` | active | no | V12-VER-01 (#186) |
| `feldlabor-round-wire-skin` | `field2d_extract_rl`, `round_wire` | active | no | NILM Feldlabor port |
| `feldlabor-wire-band-c` | `field2d_capacitance`, template `custom` | active | no | NILM Feldlabor port |
| `feldlabor-capsense-stack-c` | `field2d_capacitance`, template `custom` | active | no | NILM Feldlabor port |
| `probe-round-wire-b` | `field2d_extract_rl`, `round_wire`, `points` | active | no | field probe (#308, A1) |
| `probe-coax-e` | `field2d_capacitance`, `coax`, `points` | active | no | field probe (#308, A1) |
| `probe-custom-two-wire-b` | `field2d_extract_rl`, template `custom`, `points` | active | no | field probe (#308, A1) |
| `custom-axisym-spheres-c` | `field2d_capacitance`, template `custom` (axisymmetric), `points` | active | no | axisymmetric electrostatics (#308, A2) |
| `custom-axisym-cylinder-c` | `field2d_capacitance`, template `custom` (axisymmetric), `points` | active | no | axisymmetric electrostatics (#308, A2) |

## Tools

Merged tools; the tool definition and full input schema is
[`crates/jouleon-ai/src/tools.rs`](https://github.com/jouleon/jouleon-ai/blob/main/src/tools.rs) (the MCP contract).

| Tool | Formulation | Input | Result fields used here |
|------|-------------|-------|-------------------------|
| `field2d_convergence` | P1 Laplace, or any field tool below | Problem form: `problem: "laplace_manufactured"`, `h` (m). Mesh form: `tool` (`field2d_capacitance` or `field2d_extract_rl`), `input` (that tool's input without `refinement`), `quantity` (JSON pointer into its result), `levels` (3–4); the tool is run with `refinement` 0 … levels − 1 (h halved exactly, circles re-sampled on the true curve) | Problem form: `l2_order`, `h1_order`. Mesh form: `observed_order`, `extrapolated` (Richardson) |
| `field2d_capacitance` | F4 planar | `template` (`coax`, `concentric_shells`, `parallel_plate`), `geometry`, `materials` (ε_r per region), `side_boundary`, `fineness`, `refinement` | `c_matrix_f_per_m` (Maxwell matrix, F/m, conductor order as in the template) |
| `field2d_extract_rl` | F2 (f = 0) / F3 (f > 0), planar | `template` (`coax`, `toroid_top_view` f = 0 only; `round_wire`, `tube`, `slot_conductor`, `two_wire` also f > 0), `geometry`, `materials` (`sigma` S/m, `mu_r`, `mu_r_core`, `iron`), `frequencies` (Hz), `fineness`, `refinement` | `results[k]`, one entry per frequency: `r_ohm_per_m`, `l_h_per_m` (per unit length), `l_h` (toroid, with length_z = core height) |
| `field2d_current_flow` | F1 planar (in-plane current, thickness = length_z) | `template` (`bar`), `geometry`, `materials.sigma`, `current` (A), `fineness`, `refinement` | `r_ohm`, `power_w` |
| `field2d_capacitance`, template `microstrip` | F4 planar, open domain (Robin condition on the outer arc) | `geometry` (`width`, `height`, `strip_thickness` = 0), `materials.eps_r` | `c_matrix_f_per_m`, `c_air_f_per_m`, `eps_eff`, `z0_ohm` |
| `field2d_extract_rl`, `"formulation": "axisymmetric"` | F2 axisymmetric (f = 0) | `template` (`coaxial_coils`), `coils` (`r_min`, `r_max`, `z_min`, `z_max` in m, `turns`), `fineness`, `refinement` | `results[k].l_matrix_h` (multi-coil, H) |
| `field2d_thermal` | F6 planar steady heat conduction (V12-FEM-01) | `template` (`insulated_round_wire`, `busbar_on_plate`, `custom` with `model`, `msh` with `msh`, `msh_materials`, `msh_boundaries`), `q` (W/m³) or `current_rms` (A, RMS) with `sigma_20`, `alpha`, `iteration`; `points` | `points[k].t_c`, `t_max_c`, `region_mean_t_c[k].t_c` (°C), `boundaries[k].heat_w_per_m` (leaving), `source_w_per_m`, `energy_balance_error_w_per_m`, `electro_thermal` |
| `field2d_transient` | F5 planar, backward Euler (V12-FEM-02), MNA coupling (V12-CORE-01) | `template` (`solid_round_wire`, `stranded_coax_loop`, `custom`), `mode` (`current_driven` with `waveform`, `voltage_step` with `v_step`, `r_series`), `r_dc`, `length_z`, `h`, `t_stop`, `sample_times` | `samples[k].i_a`, `tau_63_s`, `i_final_a`, `v_end_v`, `w_end_j`; sine: `fundamental` (peak phasors, `r_ohm_per_m`, `x_ohm_per_m`, `l_h_per_m`), `p_mean_w` |
| `field2d_extract_rl` / `field2d_capacitance`, template `custom` | F2 / F3 / F4 on a free geometry model (V12-FEM-03) | `model` (custom model JSON, version 1) | as the templates |
| `field2d_extract_rl` / `field2d_capacitance` with `points` (field probe, #308 A1) | point values of the same solve, recovered gradient (`jouleon_fem2d::probe`), planar | `points` ([[x, y], …] in m); `field2d_capacitance` also `voltages` (V per conductor) | magnetic: `results[k].points[i]` with `b_x_re_t`, `b_x_im_t`, `b_y_re_t`, `b_y_im_t`, `b_abs_t` (peak phasors per 1 A; template `custom` at f = 0: `a_z_wb_per_m`, `b_x_t`, `b_y_t`, `b_abs_t`, also under `coils[c].points`); electric: `voltages_v`, `points[i]` with `phi_v`, `e_x_v_per_m`, `e_y_v_per_m`, `e_abs_v_per_m` |
| `field2d_capacitance`, template `custom`, `model_kind` axisymmetric (#308 A2) | F4 axisymmetric (r–z half plane, weight 2π·r) | `model` with `model_kind: {kind: axisymmetric}`, `points` ([[r, z], …] in m), `voltages` | `model_kind`, `c_matrix_f` (F, whole body), `energy_j` (J per V²); `points[i]` with `r_m`, `z_m`, `phi_v`, `e_r_v_per_m`, `e_z_v_per_m`, `e_abs_v_per_m` (E_r = 0 on the axis) |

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
| P1 reproduces the exact solution (linear potential) | rel 1e-8 (sparse solver rounding) | `bar-rdc`, `plate-c`, `plate-c-two-layer`, `feldlabor-capsense-stack-c` |
| Static FEM vs. closed form, default mesh | rel 0.5 % | `coax-c`, `two-conductor-cmatrix`, `coax-l`, `toroid-l`, `dc-limit` |
| Eddy current up to a/δ ≈ 10, or open domain | rel 1 % | `round-wire-skin`, `feldlabor-round-wire-skin`, `slot-conductor`, `proximity-two-wires`, `coaxial-coils-m` |
| Literature approximation formula | rel 2 % | `microstrip-*` (Hammerstad–Jensen 0.2 % plus edge singularity and domain truncation) |
| Convergence order (P1) | abs 0.2 | `laplace-manufactured`, `mesh-convergence-*` |
| Richardson-extrapolated value | rel 0.1 % | `mesh-convergence-*` |
| F6 temperatures vs. closed form | abs 0.5 % of the temperature rise (not of the °C value) | `f6-cylinder-uniform-q`, `f6-wire-insulation-convection`, `f6-sigma-t-fixed-point` |
| F6 on a structured mesh (P1 nodally exact) | abs 1e-9 K, rel 1e-9 | `f6-slab` |
| F5 step response, BE at h ≈ τ/200 | 1 % (BE stretches τ by h/(2τ) = 0.24 %) | `f5-rl-step-stranded` |
| F5 sine: ωL' vs. Z'(jω); R', P̄ vs. Z'(s_h) at the BE effective frequency | rel 2 %; rel 1 % | `f5-round-wire-sine-vs-bessel*` |
| Custom model vs. closed form | rel 0.5 % | `custom-coax-l`, `custom-coax-c`, `feldlabor-wire-band-c` |
| Field at a point (recovered gradient), default mesh | abs 0.75 % of the local field in air (0.3 radii or more from a conductor surface); 2 % of the local field next to a curved conductor surface; inside a conductor 1 % of the surface field at DC and 2 % with skin effect (a/δ ≤ 1.5); potential abs 0.5 % of the applied voltage (P1 interpolation, h²/8·\|φ''\|) | `probe-round-wire-b`, `probe-coax-e`, `probe-custom-two-wire-b` |

## Oracles

Every case has an `oracle.py` that recomputes the expected values by a route other than the
README's closed form, and asserts the closed form as a self-check (contract as in
[`tests/oracle/README.md`](../../oracle/README.md); `python3 tests/oracle/run_all.py` runs them).
Shared code is in [`field2d_oracle.py`](field2d_oracle.py):

| Route | Used by |
|-------|---------|
| Radial diffusion ODE (`solve_ivp`, no Bessel functions) | `round-wire-skin`, `feldlabor-round-wire-skin`, `dc-limit` |
| 1D diffusion ODE by shooting (no hyperbolic functions) | `slot-conductor` |
| Quadrature of Ampère's H(r) for the magnetic energy | `coax-l`, `toroid-l`, `dc-limit` |
| Quadrature of series shells / layers | `coax-c`, `plate-c*`, `two-conductor-cmatrix`, `feldlabor-wire-band-c`, `feldlabor-capsense-stack-c` |
| Cell-network (finite-volume) potential solve | `bar-rdc` |
| Spectral-domain Galerkin method of moments | `microstrip-*` (agrees with H-J to ≤ 0.12 %) |
| Neumann double-loop integral, Gauss–Legendre averaging | `coaxial-coils-m` |
| Multipole/Bessel series of two round wires | `proximity-two-wires` (the reference itself) |
| Own small P1 FEM on structured meshes (SciPy sparse) | `laplace-manufactured`, `mesh-convergence-*` |
| Point field from Ampère's / Gauss's law, checked by power series and quadrature | `probe-round-wire-b`, `probe-coax-e` |
| Line currents with images in a circle, checked by differences of A_z | `probe-custom-two-wire-b` |
| Radial heat-conduction ODE by shooting (`solve_ivp`) | `f6-wire-insulation-convection` |
| Fixed-point iteration vs. linear closed form | `f6-sigma-t-fixed-point` |
| Complex-argument Bessel solution at s_h = (1 − e^(−jωh))/h, loss by quadrature | `f5-round-wire-sine-vs-bessel*` |

## Model notes for the implementer

- `toroid-l` is modelled **planar (top view)**, not axisymmetric: the toroid's winding current
  flows in the r-z plane and its field is B_φ, which an A_φ axisymmetric formulation cannot
  represent. The axisymmetric F2 check is `coaxial-coils-m` instead. See the case READMEs.
- `two-conductor-cmatrix` uses concentric conductors so that the Maxwell matrix has a closed form;
  the matrix properties of the catalogue (symmetry, signs, row sums) follow from it.
- `proximity-two-wires` uses an exact series solution instead of stored FEMM numbers (no FEMM run
  was available; the series is exact to rounding and needs no licence question).

## V2.0 field cases (V20-VER-01, issue #201)

| Id | Status | Checks | Expected | Tolerance |
|----|--------|--------|----------|-----------|
| `field2d/custom-axisym-loop-l` | active, slow | axisymmetric custom F2 (static): one-turn loop, R = 20 mm, wire a = 2 mm, uniform J, A = 0 on a box r ≤ 120 mm, \|z\| ≤ 120 mm, h_max = 1.1 mm | Rosa/Grover ring formula μ0R[(1 + a²/8R²)ln(8R/a) − 7/4 + a²/24R²] = 66.2982 nH; the oracle's filament quadrature (Maxwell's elliptic M averaged over both cross-sections) agrees to 1.9e-7 | rel 1 %. Budget from a study in V20-VER-01: box truncation at 6R ≈ −0.25 % (6R vs. 8R vs. 4R at h = 2 mm, ∝ (R/D)³), discretisation at h = 1.1 mm ≈ −0.3 % (h = 2, 1.1, 0.8 mm at 4R; the "observed order ≈ 1.4" of that study is a mesh-family artefact, since max_element_size meshes are not self-similar; with uniform refinement of one mesh the order is ≈ 1.8–2, `crates/jouleon-fem2d/tests/axisymmetric_convergence.rs`, v2.9.0); extrapolated limit within 0.06 % of the formula. Observed −0.70 % (65.834 nH) with the A_φ kernel, −0.72 % (65.821 nH) with the ψ = r·A_φ kernel of v2.9.0. About 40 s in a debug build: slow |
| `field2d/f6-axisym-hollow-cylinder` | active (`field2d_thermal`, template custom with an axisymmetric model; `heat_w` positive = leaving) | axisymmetric F6, r_i 10 mm, r_o 30 mm, H 10 mm, λ 50, T_i 100 °C, T_o 20 °C | T(r) = T_i + (T_o − T_i)·ln(r/r_i)/ln(r_o/r_i) at 12, 17.32 (60 °C), 25 mm; volume mean ∫T r dr/∫r dr = 46.41 °C; Q = 2πλHΔT/ln(r_o/r_i) = 228.77 W (inner −Q, outer +Q) | 1e-3 of the 80 K span; Q rel 1e-3 (issue #195 acceptance 1) |
| `field2d/f6-transient-slab-first-mode` | active (`field2d_thermal`, template custom, `transient` {dt, steps, method, t_initial, max_points}) | slab L 10 mm between faces at 20 °C, start 30 °C, a = λ/ρc = 1.25e-5 m²/s, CN, dt = τ1/100, 200 steps | Fourier series Σ_odd 4θ0/(nπ)·sin(nπx/L)·e^(−n²t/τ1), τ1 = L²/(π²a) = 0.81057 s: mid-plane max and slab mean at τ1, 2τ1 | 1 % of the rise (issue #195 acceptance 2); P1 eigenvalue error (πh/L)²/12 ≈ 5e-4, CN (λdt)²/12 ≈ 1e-5 |
| `field2d/f2-saturated-gapped-ring` | active, slow (`field2d_extract_rl`, template custom, `bh_currents`, material `bh_curve`) | ring core 10–12 mm, wedge gap 10 µm at 11 mm, 2 × 100 turns, atan B-H law μ_ri 3000, J_s 1.6 T as 200 points | 1D radial-filament circuit N·I = H(B)(2π − θ_g)r + Bθ_g r/μ0 per radius, winding-area linkage by quadrature of A_z(r): λ, L_app at 0.1, 2, 20 A; L_diff at 20 A | 2 % (issue #194 acceptance 2; gap fringing ≈ 0.7 %); L_diff 3 % |

How the V2.0 cases run (V20-REF):

- `f6-transient-slab-first-mode`: `field2d_thermal` with template custom, the model's materials
  carry `rho_c` (J/(m³·K)) and `transient` = {dt, steps, method crank_nicolson, t_initial,
  max_points 1000}; `max_points` above the 201 samples keeps every step, so sample k of
  `/transient/t_max_c` and `/transient/region_mean_t_c/0/t_c` is t = k·dt. Observed: T_max
  +0.024 K at τ1 (tolerance 0.047 K), +0.008 K at 2τ1; mean +0.014 K, +0.005 K.
- `f2-saturated-gapped-ring`: `field2d_extract_rl` with `bh_currents` [0.1, 2, 20] A; the
  points carry `flux_linkage_wb`, `l_apparent_h`, `l_differential_h` for the model depth
  (per-length values × length_z = 10 mm). Custom models forbid shapes whose outlines cross, so
  the gap wedge cannot cut a core circle: the core is a C-shaped polygon (outer arc r = 12 mm,
  inner arc r = 10 mm, 360 segments, open over the gap angle θ_g = 10 µm/11 mm), the gap wedge
  and the inner winding (a polygon on the core's inner arc) touch it. Radii, gap angle, turns,
  depth, B-H table and expected values are unchanged; the oracle reads the radii from the
  polygon vertices and reproduces the stored values to 2e-13. The draft gap polygon reached
  10 µm into both windings (9.99 … 12.012 mm); now it ends at the core, a change of 2e-7 of the
  winding area. Observed: λ +0.52 % at 0.1 A, −0.005 % at 2 A, −0.011 % at 20 A, L_diff
  +0.03 %. About 60 s in a debug build: slow.
- `f6-axisym-hollow-cylinder` is **active**: `field2d_thermal` solves axisymmetric custom
  models (model_kind axisymmetric; `boundaries[k].heat_w` and `source_w` in W of the whole
  body). The temperatures pass (observed +5.7 mK, +5.5 mK, +3.0 mK, mean +3.2 mK). The stored
  heat flows use the sign of every F6 case (positive = leaving the domain, like `f6-slab`):
  inner wall −Q, outer +Q; the first draft stored heat entering, case and oracle were flipped
  (integration, 01.12.2026). Observed |Q| 5.2e-5 from the closed form.

## V2.9 field cases (milestone v2.9.0, issues #279, #280)

| Id | Status | Checks | Expected | Tolerance |
|----|--------|--------|----------|-----------|
| `field2d/axisym-solenoid-core-l` | active (`field2d_extract_rl`, custom axisymmetric) | ψ = r·A_φ F2: long solenoid, core r ≤ 5 mm μ_r 1000, stranded winding 5–7 mm N = 100, air to 12 mm, H = 10 mm, no Dirichlet boundary (natural ∂ψ/∂n = 0 = infinite solenoid) | Ampère H0 = N·I/H, flux linkage by integration over the winding (`axisym_solenoid.py`): L = 98.725 mH | rel 0.1 %; observed −3.0e-6 |
| `field2d/axisym-solenoid-saturation` | active (`field2d_extract_rl`, `bh_currents`) | same solenoid, core B-H table, currents 0.01 / 0.04 / 0.1 A put H0 on the table points 100 / 400 / 1000 A/m | 1D magnetic circuit: B_core = B(H0) read at the table point, Ψ and L_app | rel 0.1 %; observed −0.7e-6 … −2.3e-6, 12 Newton iterations |
| `field2d/axisym-f5-rl-step` | active (`field2d_transient`, custom axisymmetric, `voltage_step`) | same solenoid with μ_r 1000 behind 10 Ω, 10 V step, h = 50 µs | i(t) = V/R·(1 − e^(−tR/L)) at 5 and 10 ms, τ = 9.87 ms | rel 0.5 % (backward Euler lag ≈ 0.2 %); observed −0.19 %, −0.15 % |
| `field2d/custom-round-wire-rdc` | active (`field2d_extract_rl`, custom planar) | round wire a = 1 mm as a 256-gon (the template's outline), coaxial return 10 mm, f = 0 | R' = 1/(σ·S_256), S_256 = 128·a²·sin(2π/256) (P1 exact for uniform J; template `round_wire` gives the same value); L' = μ0/(8π) + μ0/(2π)·ln 10 | R' rel 1e-6 (observed 5e-16), L' rel 1 % (observed −0.35 %, coarse mesh) |

Notes:

- A wound toroid (ring core with a toroidal winding) is **not** an axisymmetric A_φ case: its
  current flows in the r–z plane and its field is B_φ. Its inductance stays the planar
  `toroid-l` case; the axisymmetric core cases use a solenoid on a core instead, whose closed
  form is exact for the natural boundary used here.
- The solenoid cases have no Dirichlet boundary: the axis is ψ = 0 by the formulation, and the
  natural condition on the other faces is exact for the infinite solenoid. The first ψ kernel
  tests (`crates/jouleon-fem2d/src/axisymmetric.rs`) show the same field on structured meshes;
  the A_φ P1 kernel before v2.9.0 lost about 35 % of L in a pot core at μ_r 2000 (locking).
- In the saturation case the core H is uniform, so B_core is exactly the table value whatever the
  interpolation between table points (PCHIP, Fritsch–Butland tangents since v2.9.0).
