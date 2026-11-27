# Backlog

Status: `ready` (dependencies merged), `blocked` (waits for a dependency), `done`.
In progress = an open PR `[<id>] ...` exists. Only the task-planner edits this file.
The GitHub issues (label `agent-task`) are the source of truth; this table is the index
(numbers in brackets are issues and PRs). Last refresh: wave 3, 2026-11-27.

Tasks with different roles and no dependency between them are parallel-safe. A good first wave
runs one task from each of the sections A–E at the same time.

## A. Core – loss calculator MVP (phase 1), role `core-solver`

| Id | Title | Paths | Depends | Acceptance (short) | Status |
|----|-------|-------|---------|--------------------|--------|
| P1-CORE-01 | Split `topology.rs` into `topology/{mod,buck}.rs` | `crates/jouleon-core/src/topology*` | – | No behaviour change; all tests and reference cases pass | done (#5) |
| P1-CORE-02 | Half-bridge topology (mode 1) | `crates/jouleon-core/src/topology/half_bridge.rs` | P1-CORE-01 | Closed-form RMS currents; symmetric case at m = 0; case `topology/half-bridge-m0` | done (#21) |
| P1-CORE-03 | IGBT + diode loss model | `crates/jouleon-core/src/losses/igbt.rs` (+ `losses/mod.rs`) | – | U_CE0 + r_CE·I with TC; E_on/E_off/E_rec scaling; tests at datasheet reference point | done (#6) |
| P1-CORE-04 | B6 inverter with sine PWM | `crates/jouleon-core/src/topology/b6.rs` | P1-CORE-01, P1-CORE-03 | Matches the application-note formulas in case `topology/b6-spwm-igbt` (rel 1e-9) | done (#22) |
| P1-CORE-05 | Switching-energy lookup tables E(I, V, T_j) | `crates/jouleon-core/src/losses/table.rs` | – | Bilinear interpolation, clamped extrapolation with warning flag; reproduces grid points exactly | done (#7) |
| P1-CORE-06 | Thermal network on the nodal solver (heat sink shared by devices) | `crates/jouleon-core/src/thermal/**`, `coupling.rs` | – | Case `thermal/shared-heatsink`; multi-device fixed point converges; runaway returns error | done (#8) |
| P1-CORE-07 | Foster → Cauer conversion and transient Z_th | `crates/jouleon-core/src/thermal/cauer.rs` | – | Case `thermal/foster-cauer` (rel 1e-9); R_th preserved | done (#9) |
| P1-CORE-08 | Validate core inputs (bugs B1–B7 from property tests) | `crates/jouleon-core/src/**` | P1-VER-03 | Each bug has a regression test | done (#37) |
| P1-CORE-09 | Buck: symmetric hard/soft switching rule | `crates/jouleon-core/src/topology/buck.rs` | P1-CORE-01 | LS turn-off at negative valley current counted | done (#42) |

## B. Verification (phase 1), roles `physics-verifier`, `test-engineer`

| Id | Title | Role | Paths | Depends | Acceptance (short) | Status |
|----|-------|------|-------|---------|--------------------|--------|
| P1-VER-01 | `jouleon check <dir>` CLI runner (reuse the logic of `reference_cases.rs`) | interfaces | `crates/jouleon-cli/**`, `crates/jouleon-ai/src/reference.rs` | – | Exit 0/1, readable report, `--json`; `reference_cases.rs` uses the shared code | done (#10) |
| P1-VER-02 | Thermal and topology reference cases (pending ones first) | physics-verifier | `tests/reference/**` | – | Cases from the catalogue (thermal/*, topology/buck-*, b6, half-bridge) with derivations; unimplemented tools as `pending` | done (#11) |
| P1-VER-03 | Property tests for core invariants | test-engineer | `crates/jouleon-core/tests/**`, `crates/jouleon-core/Cargo.toml` (dev-deps only) | – | proptest: RMS split, monotonicity, invalid input → error, determinism | done (#12) |
| P1-VER-04 | Python oracle skeleton | physics-verifier | `tests/oracle/**` | – | `tests/oracle/README.md`, pinned `requirements.txt` (numpy, scipy), one oracle reproducing the buck case | done (#13) |

## C. Library and IO (phase 1–2), role `library-io`

| Id | Title | Paths | Depends | Acceptance (short) | Status |
|----|-------|-------|---------|--------------------|--------|
| P1-LIB-01 | Data model with source/provenance per record | `crates/jouleon-library/**` | – | `source` field required; `example-*` parts flagged; tests | done (#14) |
| P1-LIB-02 | IGBT/diode records | `crates/jouleon-library/**` | P1-CORE-03, P1-LIB-01 | Mapping to core params tested | done (#23) |
| P2-IO-01 | Project schema v2 with migration test from v1 | `crates/jouleon-io/**` | – | v1 example file opens; round trip lossless | done (#15) |

## D. Interfaces (phase 1–3), role `interfaces`

| Id | Title | Paths | Depends | Acceptance (short) | Status |
|----|-------|-------|---------|--------------------|--------|
| P1-AI-01 | Tool-schema tests (valid JSON Schema, units in descriptions) | `crates/jouleon-ai/**` | – | Test fails when a number field has no unit in its description | done (#16) |
| P1-AI-02 | Tools `half_bridge_losses`, `b6_losses` | `crates/jouleon-ai/src/tools.rs` | P1-CORE-02 / P1-CORE-04 | Reference cases switch from `pending` to `active` | done (#30) |
| P1-AI-03 | Thermal tools (`thermal_impedance`, `thermal_step_response`, `foster_to_cauer`, `shared_heatsink_temperatures`) | `crates/jouleon-ai/src/tools.rs` | P1-CORE-06, P1-CORE-07 | Thermal cases active | done (#43) |
| P1-AI-04 | b6 tools: library IGBT id, `b6_thermal` on a shared heat sink | `crates/jouleon-ai/src/tools.rs`, `tests/reference/topology/b6-shared-heatsink/**` | P1-AI-02 | Case `topology/b6-shared-heatsink` active | in progress (#57, PR #60) |
| P5-AI-01 | Tool `field2d_convergence` | `crates/jouleon-ai/**` | P5-FEM-01 | Case `field2d/laplace-manufactured` active | in progress (#58, PR #59) |
| P3-MCP-01 | Move MCP server to `rmcp` (stdio) | `crates/jouleon-mcp/**`, `Cargo.toml` (dependency, integrator review) | – | Same tool list; protocol tests; Claude Code can connect | done (#17) |

## E. 2D field solver (phase 5, parallel to phases 1–4), role `fem2d`

| Id | Title | Paths | Depends | Acceptance (short) | Status |
|----|-------|-------|---------|--------------------|--------|
| P5-FEM-00 | Create crate, geometry types, CDT mesh of polygon sets | `crates/jouleon-fem2d/**`, `Cargo.toml` members | – | Unit square and circle meshes; min angle ≥ 20°; area sums exact | done (#18) |
| P5-FEM-01 | P1 assembly and Laplace solve | `crates/jouleon-fem2d/**` | P5-FEM-00 | Case `field2d/laplace-manufactured`, L2 order 2 ± 0.2 | in progress (#24, PR #59) |
| P5-FEM-02 | Electrostatics F4 + capacitance matrix | `crates/jouleon-fem2d/**` | P5-FEM-01 | Cases `field2d/coax-c`, `plate-c`, `two-conductor-cmatrix` | blocked (ready when #59 merges) |
| P5-FEM-03 | Magnetostatics F2, current-driven conductors | `crates/jouleon-fem2d/**` | P5-FEM-01 | Cases `field2d/coax-l`, `toroid-l` (axisymmetric may move to P5-FEM-06) | blocked (ready when #59 merges) |
| P5-FEM-04 | Time-harmonic F3, R_ac(f) | `crates/jouleon-fem2d/**` | P5-FEM-03 | Cases `field2d/round-wire-skin`, `slot-conductor`, `dc-limit` | blocked |
| P5-VER-01 | Field reference cases as `pending` (with oracles for Bessel and slot formulas) | `tests/reference/field2d/**`, `tests/oracle/**` | P1-VER-04 | All 2D catalogue rows written with derivation | done (#25) |

## F. App and integration, roles `flutter-app`, `integrator`

| Id | Title | Role | Paths | Depends | Acceptance (short) | Status |
|----|-------|------|-------|---------|--------------------|--------|
| P0-APP-01 | Generate platform folders and bridge code; buck screen calls Rust | flutter-app | `app/**`, `crates/jouleon-ffi/**` | – (needs a machine with Flutter) | `flutter run -d linux` shows buck losses from Rust | ready |
| P0-APP-02 | Plot prototype: 100 000 points with Rust-side decimation | flutter-app | `app/**`, `crates/jouleon-ffi/**` | P0-APP-01 | 60 fps pan/zoom on desktop; decimation tested in Rust | blocked |
| P0-INT-01 | `cargo deny` licence gate and WASM check for core in CI | integrator | `.github/workflows/**`, `deny.toml` | – | CI fails on a GPL dependency; core builds for wasm32 | done (#20) |
| P0-INT-02 | Flutter job in CI | integrator | `.github/workflows/**` | P0-APP-01 | `flutter analyze` and `flutter test` on Linux | blocked |
