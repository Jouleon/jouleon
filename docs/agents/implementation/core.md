# Implementation instructions: `jouleon-core`

Role: `core-solver`. Owned paths: the repository [jouleon/jouleon-core](https://github.com/jouleon/jouleon-core)
(moved out of `crates/jouleon-core/` in R3, #322). Paths below are relative to its root.
Background: [strategy §5](../../strategy.md#5-computation-core-electrical-and-thermal-simulation).

## Purpose

The physics core: network solver (nodal analysis today, full MNA from phase 4), loss models,
thermal models, electro-thermal coupling and the analytic topology calculations (simulation
mode 1). Everything else in Jouleon calls into this crate.

## Module map

| Module | Today (phase 0) | Next |
|--------|-----------------|------|
| `network` | Dense nodal analysis, conductances + current sources | Sparse LU (`faer`), MNA with voltage sources and inductors, transient (trapezoidal/BDF2, step control), Newton for nonlinear parts (phase 4) |
| `losses` | MOSFET: R_DS(on)(T_j) linear, E_on/E_off scaled linearly | Lookup tables E(I, V, T_j) with bilinear interpolation, body diode / Q_rr, IGBT + diode (U_CE0 + r_CE·I), capacitor ESR, Steinmetz/iGSE core loss, Dowell winding loss (phase 1) |
| `thermal` | Foster model, steady-state T_j | Cauer model, Foster → Cauer conversion, heat sink / TIM / case as network elements, transient Z_th response |
| `topology` | Synchronous buck (CCM) | Half bridge, B6 inverter with sine PWM (SPWM, SVPWM), boost; DCM detection |
| `coupling` | Fixed-point T_j iteration | Multi-device coupling (shared heat sink), damping, runaway detection with clear error |

Keep modules small. A new topology is a new file under `topology/` once there are two or more.

## Rules for this crate

- **No I/O, no global state, no threads, no `println!`.** No dependency that pulls in `std::fs`,
  networking or a C library. Allowed: `serde` (derive only), `faer`, `num-complex`, small pure-Rust
  math crates. Check new dependencies with `scripts/check.sh --mobile`.
- **Deterministic.** Same input, same output bits on all platforms where reasonable. No
  `HashMap` iteration order in results; use `Vec` or `BTreeMap`.
- **Validate inputs** at public entry points (`validate()` methods returning
  `Error::InvalidParameter` with the parameter name and the violated range).
- **Numerical failure is an error, not NaN.** Check `is_finite()` on solver outputs; return
  `Error::SingularMatrix` or `Error::NoConvergence { iterations }`.
- **Units in names when ambiguous:** `t_j` is °C, `delta_t` is K, `e_on` is J.
- **Formulas cite their source** in the doc comment (textbook, application note, or a derivation
  in the comment). Example: "RMS of a trapezoid: I_rms² = D·(I² + ΔI²/12)".
- Keep public types `serde`-serialisable; `jouleon-io` and `jouleon-ai` depend on it.

## How to add a loss model (pattern)

1. Parameter struct with datasheet quantities and units in doc comments, `validate()`.
2. Pure function(s) `fn loss(&self, operating_point, t_j) -> f64` without side effects.
3. Unit tests at the reference point of the datasheet values (loss must equal the datasheet energy
   × frequency there) and at least one scaling test.
4. A verification test in `tests/` against an independent closed form or
   literature example (see [physics-validation.md](../verification/physics-validation.md)).
5. If it is user-visible: request a tool in `jouleon-ai` (interfaces role) and a field in
   `jouleon-io` (library-io role) via the PR's "Requests to other areas" section, or plan the
   whole feature as a cross-repo task ([../README.md](../README.md#cross-repo-tasks)).

## How to add a topology (pattern)

1. `XxxOperatingPoint` with `validate()` and a `losses(...)` / `losses_coupled(...)` pair like the buck.
2. Derive RMS and average switch currents analytically; write the derivation in the doc comment.
3. Tests: energy balance (sum of device I²R matches the RMS split), limits (D→0, D→1, ripple→0),
   symmetric cases (half bridge at m = 0 gives equal device losses).
4. Reference case in `tests/reference/topology/` of the umbrella (physics-verifier can do it;
   request it in the PR). It runs through a tool, so it needs the tool and the new core tag there.

## MNA / transient solver (phase 4) guidance

- Separate *assembly* (stamps per element) from *solving* (sparse LU, reuse symbolic
  factorisation when the pattern is unchanged).
- Element trait with `stamp_dc`, `stamp_transient(dt, method)`, and for nonlinear parts
  `stamp_newton`. Ideal switches as piecewise-linear R_on/R_off first.
- Step control: local truncation error estimate; never silently drop below `dt_min`, return an error.
- Verification: RC and RL step responses, RLC ring-down (damping and frequency), energy balance per
  period, comparison with closed-form buck waveforms.

## Done means

- `scripts/check.sh` passes, plus `scripts/check.sh --mobile` when dependencies changed.
- Every new public item has a doc comment with units.
- Unit tests + at least one independent verification test per new model.
- No change outside jouleon-core. A change that breaks call sites in the repositories above is
  a major version and a cross-repo task that fixes them ([../README.md](../README.md#cross-repo-tasks)).
