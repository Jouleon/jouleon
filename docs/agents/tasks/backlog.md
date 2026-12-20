# Backlog

> **Archive.** This index covers the phases 1–4 and is no longer extended. Since the
> multi-repo split (v3.0.0, #319–#325) tasks are GitHub issues in the repository where the work
> happens ([tasks/README.md](README.md#where-tasks-live)), and the `crates/jouleon-*` paths
> below are now the roots of the repositories of the same name (except: `crates/jouleon-py` is
> jouleon-python, `crates/jouleon-surrogate` and `crates/jouleon-llm` are folders of jouleon-io
> and jouleon-ai, `crates/jouleon-ffi` and `app/` are in jouleon-app).

Status: `ready` (dependencies merged), `blocked` (waits for a dependency), `done`.
`in progress` = the issue has the label `status:in-progress` or an open PR `[<id>] ...` exists.
Only the task-planner (or the integrator in a task that names this file) edits it.
The GitHub issues (label `agent-task`) are the source of truth; this table is the index
(`#n` is the issue, `PR #m` the pull request that closed it). Last refresh: 2026-11-29: phases 2 and 3
done (last PR #117, P3-APP-06); phase 4 tasks added (section G).

Tasks with different roles and no dependency between them are parallel-safe. A good first wave
runs one task from each of the sections A–E at the same time.

## A. Core – loss calculator MVP (phase 1), role `core-solver`

| Id | Title | Paths | Depends | Acceptance (short) | Status |
|----|-------|-------|---------|--------------------|--------|
| P1-CORE-01 | Split `topology.rs` into `topology/{mod,buck}.rs` | `crates/jouleon-core/src/topology*` | – | No behaviour change; all tests and reference cases pass | done (#5, PR #32) |
| P1-CORE-02 | Half-bridge topology (mode 1) | `crates/jouleon-core/src/topology/half_bridge.rs` | P1-CORE-01 | Closed-form RMS currents; symmetric case at m = 0; case `topology/half-bridge-m0` | done (#21, PR #48) |
| P1-CORE-03 | IGBT + diode loss model | `crates/jouleon-core/src/losses/igbt.rs` (+ `losses/mod.rs`) | – | U_CE0 + r_CE·I with TC; E_on/E_off/E_rec scaling; tests at datasheet reference point | done (#6, PR #36) |
| P1-CORE-04 | B6 inverter with sine PWM | `crates/jouleon-core/src/topology/b6.rs` | P1-CORE-01, P1-CORE-03 | Matches the application-note formulas in case `topology/b6-spwm-igbt` (rel 1e-9) | done (#22, PR #46) |
| P1-CORE-05 | Switching-energy lookup tables E(I, V, T_j) | `crates/jouleon-core/src/losses/table.rs` | – | Bilinear interpolation, clamped extrapolation with warning flag; reproduces grid points exactly | done (#7, PR #36) |
| P1-CORE-06 | Thermal network on the nodal solver (heat sink shared by devices) | `crates/jouleon-core/src/thermal/**`, `coupling.rs` | – | Case `thermal/shared-heatsink`; multi-device fixed point converges; runaway returns error | done (#8, PR #39) |
| P1-CORE-07 | Foster → Cauer conversion and transient Z_th | `crates/jouleon-core/src/thermal/cauer.rs` | – | Case `thermal/foster-cauer` (rel 1e-9); R_th preserved | done (#9, PR #39) |
| P1-CORE-08 | Validate core inputs (bugs B1–B7 from property tests) | `crates/jouleon-core/src/**` | P1-VER-03 | Each bug has a regression test | done (#37, PR #44) |
| P1-CORE-09 | Buck: symmetric hard/soft switching rule | `crates/jouleon-core/src/topology/buck.rs` | P1-CORE-01 | LS turn-off at negative valley current counted | done (#42, PR #45) |

## B. Verification (phase 1), roles `physics-verifier`, `test-engineer`

| Id | Title | Role | Paths | Depends | Acceptance (short) | Status |
|----|-------|------|-------|---------|--------------------|--------|
| P1-VER-01 | `jouleon check <dir>` CLI runner (reuse the logic of `reference_cases.rs`) | interfaces | `crates/jouleon-cli/**`, `crates/jouleon-ai/src/reference.rs` | – | Exit 0/1, readable report, `--json`; `reference_cases.rs` uses the shared code | done (#10, PR #33) |
| P1-VER-02 | Thermal and topology reference cases (pending ones first) | physics-verifier | `tests/reference/**` | – | Cases from the catalogue (thermal/*, topology/buck-*, b6, half-bridge) with derivations; unimplemented tools as `pending` | done (#11, PR #41) |
| P1-VER-05 | Reference case: B6 on a shared heat sink with temperature-dependent library device | physics-verifier | `tests/reference/topology/b6-shared-heatsink-tc/**` | P1-AI-04 | Active case with own electro-thermal fixed point in the oracle | done (#62, PR #67) |
| P1-VER-03 | Property tests for core invariants | test-engineer | `crates/jouleon-core/tests/**`, `crates/jouleon-core/Cargo.toml` (dev-deps only) | – | proptest: RMS split, monotonicity, invalid input → error, determinism | done (#12, PR #38) |
| P1-VER-04 | Python oracle skeleton | physics-verifier | `tests/oracle/**` | – | `tests/oracle/README.md`, pinned `requirements.txt` (numpy, scipy), one oracle reproducing the buck case | done (#13, PR #40) |

## C. Library and IO (phase 1–2), role `library-io`

| Id | Title | Paths | Depends | Acceptance (short) | Status |
|----|-------|-------|---------|--------------------|--------|
| P1-LIB-01 | Data model with source/provenance per record | `crates/jouleon-library/**` | – | `source` field required; `example-*` parts flagged; tests | done (#14, PR #35) |
| P1-LIB-02 | IGBT/diode records | `crates/jouleon-library/**` | P1-CORE-03, P1-LIB-01 | Mapping to core params tested | done (#23, PR #52) |
| P2-IO-01 | Project schema v2 with migration test from v1 | `crates/jouleon-io/**` | – | v1 example file opens; round trip lossless | done (#15, PR #47) |

## D. Interfaces (phase 1–3), role `interfaces`

| Id | Title | Paths | Depends | Acceptance (short) | Status |
|----|-------|-------|---------|--------------------|--------|
| P1-AI-01 | Tool-schema tests (valid JSON Schema, units in descriptions) | `crates/jouleon-ai/**` | – | Test fails when a number field has no unit in its description | done (#16, PR #34) |
| P1-AI-02 | Tools `half_bridge_losses`, `b6_losses` | `crates/jouleon-ai/src/tools.rs` | P1-CORE-02 / P1-CORE-04 | Reference cases switch from `pending` to `active` | done (#30, PR #56) |
| P1-AI-03 | Thermal tools (`thermal_impedance`, `thermal_step_response`, `foster_to_cauer`, `shared_heatsink_temperatures`) | `crates/jouleon-ai/src/tools.rs` | P1-CORE-06, P1-CORE-07 | Thermal cases active | done (#43, PR #49) |
| P1-AI-04 | b6 tools: library IGBT id, `b6_thermal` on a shared heat sink | `crates/jouleon-ai/src/tools.rs`, `tests/reference/topology/b6-shared-heatsink/**` | P1-AI-02 | Case `topology/b6-shared-heatsink` active | done (#57, PR #60) |
| P5-AI-01 | Tool `field2d_convergence` | `crates/jouleon-ai/**` | P5-FEM-01 | Case `field2d/laplace-manufactured` active | done (#58, PR #59) |
| P5-AI-02 | Tool `field2d_capacitance` | `crates/jouleon-ai/src/tools.rs` | P5-FEM-02 | Cases `field2d/coax-c`, `plate-c*`, `two-conductor-cmatrix` active | done (#63, PR #65) |
| P5-AI-03 | Tool `field2d_extract_rl` (f = 0) | `crates/jouleon-ai/src/tools.rs` | P5-FEM-03 | Cases `field2d/coax-l`, `toroid-l` active | done (#64, PR #66) |
| P5-AI-04 | `field2d_extract_rl` for f > 0 (R_ac, L_ac) | `crates/jouleon-ai/src/tools.rs`, `tests/reference/field2d/**` (status) | P5-FEM-04 | Cases `field2d/round-wire-skin`, `slot-conductor`, `dc-limit` active | done (#68, PR #70) |
| P5-AI-05 | Generic mesh-convergence mode for `field2d_convergence` | `crates/jouleon-ai/src/tools.rs`, `tests/reference/field2d/mesh-convergence-*/**` (status) | P5-FEM-02, P5-FEM-03 | Cases `field2d/mesh-convergence-*` active (observed order, Richardson value) | done (#69, PR #71) |
| P3-MCP-01 | Move MCP server to `rmcp` (stdio) | `crates/jouleon-mcp/**`, `Cargo.toml` (dependency, integrator review) | – | Same tool list; protocol tests; Claude Code can connect | done (#17, PR #51) |

## E. 2D field solver (phase 5, parallel to phases 1–4), role `fem2d`

| Id | Title | Paths | Depends | Acceptance (short) | Status |
|----|-------|-------|---------|--------------------|--------|
| P5-FEM-00 | Create crate, geometry types, CDT mesh of polygon sets | `crates/jouleon-fem2d/**`, `Cargo.toml` members | – | Unit square and circle meshes; min angle ≥ 20°; area sums exact | done (#18, PR #54) |
| P5-FEM-01 | P1 assembly and Laplace solve | `crates/jouleon-fem2d/**` | P5-FEM-00 | Case `field2d/laplace-manufactured`, L2 order 2 ± 0.2 | done (#24, PR #59) |
| P5-FEM-02 | Electrostatics F4 + capacitance matrix | `crates/jouleon-fem2d/**` | P5-FEM-01 | Cases `field2d/coax-c`, `plate-c`, `two-conductor-cmatrix` | done (#28, PR #65) |
| P5-FEM-03 | Magnetostatics F2, current-driven conductors | `crates/jouleon-fem2d/**` | P5-FEM-01 | Cases `field2d/coax-l`, `toroid-l` (axisymmetric moved to P5-FEM-06) | done (#29, PR #66) |
| P5-FEM-04 | Time-harmonic F3, R_ac(f) | `crates/jouleon-fem2d/**` | P5-FEM-03 | Cases `field2d/round-wire-skin`, `slot-conductor`, `dc-limit` | done (#31, PR #70) |
| P5-FEM-05 | Unify circle-preserving refinement | `crates/jouleon-fem2d/**` | P5-AI-05 | One refinement path, nearest-circle assignment; toroid repro refines; field cases stay in tolerance | done (#72, PR #76) |
| P5-FEM-06 | Axisymmetric magnetostatics, mutual inductance of coaxial coils | `crates/jouleon-fem2d/**`, `crates/jouleon-ai/src/tools.rs` (additive), `tests/reference/field2d/coaxial-coils-m/**` (status) | P5-FEM-05 | Case `field2d/coaxial-coils-m` active; test vs. elliptic-integral M of two loops | done (#74, PR #79) |
| P5-FEM-07 | Current flow F1 and microstrip capacitance (open domain) | `crates/jouleon-fem2d/**`, `crates/jouleon-ai/src/tools.rs` (additive), `tests/reference/field2d/{bar-rdc,microstrip-c*}/**` (status) | P5-FEM-05 | Cases `field2d/bar-rdc` (rel 1e-8), `microstrip-c*` (2 %) active | done (#75, PR #78) |
| P5-FEM-08 | Mesher terminates when the convex hull has non-input edges | `crates/jouleon-fem2d/**` | – | Star-polygon repro from CI meshes; proptest seed recorded | done (#80, PR #81) |
| P5-VER-01 | Field reference cases as `pending` (with oracles for Bessel and slot formulas) | `tests/reference/field2d/**`, `tests/oracle/**` | P1-VER-04 | All 2D catalogue rows written with derivation | done (#25, PR #53) |

## F. App and integration, roles `flutter-app`, `integrator`

| Id | Title | Role | Paths | Depends | Acceptance (short) | Status |
|----|-------|------|-------|---------|--------------------|--------|
| P0-APP-01 | Generate platform folders and bridge code; buck screen calls Rust | flutter-app | `app/**`, `crates/jouleon-ffi/**` | – | `flutter run -d linux` shows buck losses from Rust | done (#19, PR #83) |
| P0-APP-02 | Plot prototype: 100 000 points with Rust-side decimation | flutter-app | `app/**`, `crates/jouleon-ffi/**` | P0-APP-01 | 60 fps pan/zoom on desktop; decimation tested in Rust | done (#26, PR #85; GPU fps still to confirm on hardware) |
| P0-INT-01 | `cargo deny` licence gate and WASM check for core in CI | integrator | `.github/workflows/**`, `deny.toml` | – | CI fails on a GPL dependency; core builds for wasm32 | done (#20, PR #50) |
| P0-INT-02 | Flutter job in CI | integrator | `.github/workflows/**` | P0-APP-01 | `flutter analyze` and `flutter test` on Linux | done (#27, PR #84) |
| P0-INT-03 | Skip slow reference cases in the debug gate; refresh field2d case table | integrator | `crates/jouleon-ai/src/reference.rs`, `crates/jouleon-ai/tests/reference_cases.rs`, `scripts/check.sh`, `.github/workflows/ci.yml`, `tests/reference/field2d/README.md`, `docs/agents/**` | – | Slow cases run once (release `jouleon check`), CI runs every active case; check.sh faster | done (#73, PR #77) |

## G. Transient solver (phase 4)

| Id | Title | Role | Paths | Depends | Acceptance (short) | Status |
|----|-------|------|-------|---------|--------------------|--------|
| P4-CORE-01 | MNA circuit model, DC operating point, fixed-step transient (TR/BDF2) | core-solver | `crates/jouleon-core/src/circuit/**`, `lib.rs` (additive), `crates/jouleon-core/tests/circuit_*.rs` | – | RC/RL step rel 1e-4, order 2 ± 0.15 under h halving; RLC ω_d, α within 1e-3; DC divider/bridge | ready (#118) |
| P4-VER-01 | Phase-4 reference cases (pending) with proposed tool schemas and oracles | physics-verifier | `tests/reference/transient/**`, `tests/oracle/**`, `docs/agents/verification/physics-validation.md` (phase-4 rows), `docs/agents/tasks/backlog.md` | – | Oracles reproduce every expected value; `jouleon check` reports the cases pending | in progress (#119) |
| P4-CORE-02 | Ideal switches, diodes, switching events; adaptive step control (mode 2) | core-solver | `crates/jouleon-core/src/circuit/**`, `crates/jouleon-core/tests/circuit_*.rs` | P4-CORE-01 | Ideal buck ΔI_L within 1e-3; diode commutation; dead time in both current signs; `StepTooSmall` | blocked (#120) |
| P4-CORE-03 | Loss extraction from waveforms, electro-thermal coupling (modes 2/3) | core-solver | `crates/jouleon-core/src/circuit/losses.rs`, `crates/jouleon-core/src/losses/**` (additive), `crates/jouleon-core/tests/circuit_losses*.rs` | P4-CORE-02 | Energy balance 1e-6·P_in; example-* buck = mode 1 within 1e-3; T_j within 1e-3 K | blocked (#121) |
| P4-CORE-04 | Periodic steady state by shooting (mode 3), templates buck / half bridge / B6 | core-solver | `crates/jouleon-core/src/circuit/shooting.rs`, `crates/jouleon-core/src/circuit/templates/**`, `crates/jouleon-core/src/topology/**` (additive), `crates/jouleon-core/tests/circuit_shooting*.rs` | P4-CORE-02, P4-CORE-03 | Shooting = brute force within 1e-6, ≤ 10 Newton iterations; HB/B6 vs. mode 1; DCM buck | blocked (#122) |
| P4-AI-01 | Tools `transient_simulate`, `periodic_steady_state`; activate transient cases | interfaces | `crates/jouleon-ai/**` (tools.rs additive), `crates/jouleon-mcp/**`, `crates/jouleon-py/**`, `crates/jouleon-cli/**`, `tests/reference/transient/**` (status only) | P4-CORE-04, P4-VER-01 | All `transient/*` cases active and passing; MCP lists the tools | blocked (#123) |
| P4-IO-01 | Project schema v4 with simulation mode; SPICE netlist subset import | library-io | `crates/jouleon-io/**` | P4-CORE-04 | v3 → v4 migration round-trips; imported RC netlist = `transient/rc-step` | blocked (#124) |
| P4-APP-01 | App: mode selector and waveform view (switching/shooting simulation) | flutter-app | `app/**`, `crates/jouleon-ffi/**` (additive) | P4-IO-01, P4-AI-01 | Widget tests; ffi mode-3 buck losses = core call | blocked (#125) |
| P4-VER-02 | Independent validation of modes 2/3: proptests and mode cross-check | test-engineer | `crates/jouleon-core/tests/circuit_props*.rs`, `tests/reference/transient/**` (new cross-check cases) | P4-CORE-04 | Each found bug has a regression test and an issue; proptests < 60 s in debug | blocked (#126) |

## H. Phase 4/5 rest (milestone v0.2.0-alpha "Phase 4/5 abrunden")

Follow-ups collected in #132 and the phase-5 coupling of magnetics losses to the FEM.

| Id | Title | Role | Paths | Depends | Acceptance (short) | Status |
|----|-------|------|-------|---------|--------------------|--------|
| P4-CORE-05 | Phase-4 core follow-ups: cancel/progress hook, decimation and ringdown in core, DC start, loss breakdown | core-solver | `crates/jouleon-core/src/circuit/**`, `crates/jouleon-ai/src/tools/measure.rs`, `crates/jouleon-ai/src/tools.rs` (internals), `crates/jouleon-ffi/src/**` except `api.rs` signatures | – | see issue | ready (#134) |
| P5-CORE-01 | Magnetics loss models: iGSE core loss, winding loss from R_ac(f), Dowell | core-solver | `crates/jouleon-core/src/losses/magnetics.rs` (new), `losses/mod.rs`, `topology/buck.rs` (additive), `lib.rs` (additive) | – | iGSE sine = Steinmetz (rel 1e-9); Dowell F_R → 1 at Δ = 1e-3; triangle Fourier series within its bound; F_R ≡ 1 gives I_rms²·R_dc | ready (#135) |
| P5-VER-02 | Reference cases for magnetics losses and FEM coupling; oracle re-run on Python 3.15 | physics-verifier | `tests/reference/losses/**`, `tests/reference/field2d/round-wire-copper-loss/**`, `tests/reference/topology/b6-*/**`, `tests/oracle/**`, `physics-validation.md` (rows), this section | – | Cases pending with derivations and oracles; b6 cases on `reverse_recovery_w`; `run_all.py` passes on 3.15 | in progress (#136) |
| P5-FEM-09 | Field maps, R_ac(f) sweep, winding/busbar templates | fem2d | `crates/jouleon-fem2d/**` | – | FieldMap |J| vs. Bessel within 2 %; foil F_R vs. Dowell within 3 %; `rac_sweep` F_R → 1 at f → 0 | ready (#137) |
| P5-IO-02 | Project schema v5: inductor with winding/core data, simulation folded into Project | library-io | `crates/jouleon-io/**`, `crates/jouleon-library/**` (generic example magnetic material) | P5-CORE-01 | see issue | blocked (#138) |
| P5-AI-06 | Tools `magnetics_losses`, `field2d_rac_sweep`, `field2d_field_map`; activate cases | interfaces | `crates/jouleon-ai/**` (additive), `crates/jouleon-mcp/**`, `crates/jouleon-cli/**`, `crates/jouleon-py/**`, `examples/**`, `tests/reference/{losses,field2d}/**` (status) | P5-CORE-01, P5-FEM-09, P5-VER-02 | All P5-VER-02 cases active and passing | blocked (#139) |
| P5-APP-02 | Field page with field images, R_ac(f) into the project inductor, real cancel | flutter-app | `app/**`, `crates/jouleon-ffi/**` (`api.rs` additive) | P4-CORE-05, P5-FEM-09, P5-IO-02 | see issue | blocked (#140) |
