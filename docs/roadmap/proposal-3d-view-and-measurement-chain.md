# Proposal: 3D views, sensors and measurement chain – Jouleon and the NILM field lab

Status: 2026-12-11. **Decided and started** (see section 8): split C, all five Jouleon
packages A1 to A5. A1 (field probe), A3 (controlled sources, operational amplifiers),
A2 (axisymmetric electrostatics), A4 (measurement chain blocks) and A5 (3D view in the app)
are implemented. Requested by Lukas from the NILM project.
Issues: Jouleon [#308](https://github.com/jouleon/jouleon/issues/308) (general part),
NILM_poc [#30](https://github.com/lki1354/NILM_poc/issues/30) (field lab as a separate application).
This document sets the options side by side, recommends one and breaks it down into work
packages. Lukas's decisions are in section 8. `docs/strategy.md` and the schedule stay unchanged.

## Summary

- **Question:** How do the 3D simulations and the sensor models of the NILM field lab get into
  Jouleon, or is a separate NILM application that uses Jouleon better?
- **Recommendation:** split. Jouleon gets five general building blocks (field probe,
  axisymmetric electrostatics, ideal operational amplifier, measurement chain blocks, 3D view
  of the 2D results). The field lab stays a separate application for the NILM project, keeps
  its 3D views and calculates with the Jouleon core as WebAssembly.
- **No 3D field solver.** The strategy explicitly rules out 3D (§6, risk table §12).
  The proposal keeps to that: here 3D only means the *display* of 2D and axisymmetric
  results.

## 1. Starting point

### 1.1 What the field lab can do today

The field lab (`lki1354/NILM_poc`, `android-app/`) is an Android app with a Kotlin shell. The
simulations run as local HTML pages in a WebView; the physics is in about 1,200 lines of
JavaScript, the 3D display in three.js (WebGL).

| Simulation | Physics | 3D view | Type of calculation |
|---|---|---|---|
| Magnetic field of a round wire | B field, skin effect (Bessel) | Conductor, field rings, section plate with current density, probe | closed-form formula |
| Coax field probe | E field conductor against copper strip, coupling capacitance | Conductor, strip, radial field lines, equipotential surfaces | closed-form formula; fringing field at the strip edges only sketched |
| Capacitive voltage sensor | Plate capacitances, bias network, INA332, ADS131M04 | none (schematic as SVG) | Plate formula, transfer function |
| CT220 current sensor | Field coupling, TMR sensor, RC, ADS131M04 with Sinc3 | none (signal chain as SVG) | Approximation formulas, time step 5 µs |

### 1.2 What is already transferred

- The three field problems are reference cases in Jouleon
  (`tests/reference/field2d/feldlabor-*`, PR #304), checked against closed-form formulas.
  Finding: The app calculates the asymmetry ΔC of the capacitive sensor with a
  series formula that holds only for a floating top plate. In the sensor, the top
  plate shields the bottom plate. For the ideal plate stack of the reference case (equal
  areas), ΔC is 9.57 times as large as the series formula gives; for the geometry of the app,
  the field study in NILM_poc (`jouleon-studies/`) gives 0.482 pF instead of 0.051 pF, which is 9.4 times.
- The current measurement chain is a Rust crate in NILM_poc (`nilm/crates/nilm-sensor`, PR 19 there):
  ADS131M04 (clock, codes, Sinc3, decimation) and CT220 (coupling, sensor pole, noise,
  saturation, RC). The numbers agree with the JavaScript of the app.

### 1.3 What Jouleon lacks for this today (state v2.13.0, checked in the code)

| Gap | State today | Consequence |
|---|---|---|
| Field value at a point | Field maps give values per triangle for display; no tool returns B or E at a coordinate | The coupling "tesla per ampere at the sensor location" cannot be queried directly |
| Axisymmetric electrostatics | F4 exists only in plane form (`require_planar` in `custom.rs`) | A strip of finite width around a conductor or a round sensor plate cannot be calculated; the fringing field at edges is missing |
| Amplifier in the circuit solver | Elements: R, L, C, sources, switch, diode, IGBT, transformer; no controlled sources, no operational amplifier | Sensor amplifiers (INA332), integrators and controllers cannot be modelled |
| Sensor and converter models | none | What a controller or instrument really sees of the current (bandwidth, noise, sampling, aliasing) is missing |
| 3D display | Field map as 2D triangle mesh with colour scale and contour lines (`field_map_view.dart`) | No spatial view |

## 2. The basic question: build into Jouleon or a separate application?

| | A: everything in Jouleon | B: separate NILM application that uses Jouleon | **C: split (recommended)** |
|---|---|---|---|
| Idea | Field lab pages as new pages of the Jouleon app | Field lab stays, Jouleon stays unchanged | General parts go to Jouleon, NILM-specific parts stay in the field lab |
| Fits the purpose of Jouleon | no: a specific sensor board and NILM presets do not belong in a general tool for power electronics | yes | yes |
| 3D views | would have to be rebuilt in Flutter | stay as they are (three.js) | stay in the field lab; Jouleon gets at most a simple view of its own |
| Benefit for other Jouleon users | low | none | high: every current controller needs a field probe, amplifier and measurement chain |
| Effort | high | medium | medium, in small independent packages |
| Coupling of the projects | NILM changes need Jouleon releases | loose | loose: the field lab embeds a fixed Jouleon version |
| Licence | – | both repos AGPL-3.0-or-later plus commercial, same rights holder: no obstacle | same as B |

**Recommendation C.** Reasons:

1. Jouleon is a tool for losses and fields in power electronics. A CT220 on an
   ADS131M04 is a measurement task of another project. The *building blocks* below it
   are general, though: every current controller has a sensor, an amplifier and a converter.
2. The 3D views exist already, they run and they fit the sensor board. Rebuilding
   them in Flutter costs time and brings nothing new to the NILM project.
3. The Jouleon core is built to be embedded: `jouleon-fem2d` depends only on
   `jouleon-core`, `spade`, `num-complex` and `serde`, all pure Rust, and the CI checks the
   build for WebAssembly and Android on every PR.
4. The rule "physics only in the core" (AGENTS.md, rule 1) stays met in both projects:
   The field lab displays, Rust calculates.

## 3. Recommended split

| Building block | Where | Why |
|---|---|---|
| Field value at the probe (B, E) | Jouleon (A1) | general: sensor placement, field strength at insulation distances |
| Axisymmetric electrostatics | Jouleon (A2) | general: bushings, rings, winding ends |
| Controlled sources, ideal operational amplifier | Jouleon (A3) | general: measurement amplifiers, controllers, drivers |
| Current sensor and converter as behavioural blocks | Jouleon (A4), template `nilm-sensor` | general: what the controller sees of the inductor current |
| 3D view of 2D results | Jouleon (A5), optional | illustrative, but no new calculated value |
| CT220, ADS131M04 and INA332 values, presets of architecture v7 | NILM field lab | specific parts of a specific board |
| 3D views of round wire and coax probe (three.js) | NILM field lab | exist, stay |
| Capacitive sensor chain | NILM (`nilm-sensor`, B1) | board-specific; uses the capacitances from Jouleon |
| Device detection, estimation, tracker | NILM (`nilm/`) | has nothing to do with Jouleon |
| 3D field solver | nowhere | see section 6 |

## 4. Part A: work packages for Jouleon

Each package is useful on its own and can be checked separately. The efforts are rough
estimates in agent days at the pace so far, not commitments.

### A1 Field probe (small, about 1 day, role fem2d + interfaces)

- **What:** The field tools take a list of points and return the field quantities there:
  B_x, B_y, |B| in T (F2, F3 as pointer), E_x, E_y, |E| in V/m and φ in V (F4), A_z in
  Wb/m. With a conductor current of 1 A, |B| is directly the coupling in T/A.
- **Why:** Sensor placement above a trace or busbar with real geometry
  (conductor thickness, return conductor, neighbouring phase, shield plate), instead of the
  three approximation formulas of the field lab. In Jouleon itself: field strength at an insulation distance as a number.
- **Interface:** additive field `points: [[x, y], …]` on `field2d_extract_rl`,
  `field2d_capacitance` and `field2d_field_map`; result `points[k]` with a unit per field.
  The tool schemas are contract files (`tools.rs`); the change is purely additive.
- **Verification:** µ0·I/(2πr) outside a round wire (1 %), E(r) = U/(r·ln(b/a)) in a coaxial cable
  (1 %), value inside the conductor against the Bessel solution. P1 elements have piecewise constant
  gradients; the probe therefore needs smoothing (average over the neighbouring triangles) and
  a documented accuracy.
- **Implemented (2026-12-11):** `jouleon_fem2d::probe`. Instead of the average over the
  neighbouring triangles, the gradient is recovered: At each node, a quadratic
  polynomial is fitted to the node potentials of the surroundings, never across a material boundary or
  a conductor surface (Zhang and Naga 2005). This is about ten times more accurate than the
  element gradient. Measured on the standard mesh: in air around the round wire 0.18 % on average and
  1.2 % at the worst point (directly at the conductor surface; from 0.3 radii distance below
  0.5 %), in the conductor 1 to 1.4 % of the surface field up to a/δ = 1.4 and up to 5 % in the
  skin layer at a/δ = 6 to 20, in the coaxial cable up to 2.0 % at the inner conductor; after
  one refinement 1.4 % in the skin layer, otherwise below 1 %. The tolerances of the reference cases
  `probe-*` are 0.75 % in air, 2 % at the curved conductor and in the conductor with skin effect, 1 %
  in the conductor at DC. Plane models only.

### A2 Axisymmetric electrostatics (medium, about 2 days, role fem2d)

- **What:** F4 in r-z coordinates, capacitance matrix in F (whole body, not per metre), as a
  template and in the free geometry model. The axisymmetric foundation is already there for F2, F5 and F6.
- **Why:** Strip of finite width around a conductor (the coax probe including the fringing field at the
  edges), round plates, rings, bushings. For Jouleon: winding capacitances of
  round coils.
- **Verification:** concentric spheres C = 4πε·ab/(b − a) (0.5 %), long coaxial piece against
  2πε·l/ln(b/a), plate capacitor with guard ring against ε·A/d.
- **Implemented:** `jouleon_fem2d::electrostatics::axisymmetric_capacitance_matrix` and
  `axisymmetric_potential` (stiffness with 2π·r̄ per triangle, exact for P1),
  `BuiltModel::axisymmetric_electrostatic_problem` and
  `probe::probe_electrostatic_axisymmetric`. The field probe mirrors the support points
  at the axis to −r (φ is even in r), but only if the region itself touches the axis
  (otherwise the mirror image would lie above a thin conductor on the axis), so E_r is 0 on the axis; without mirroring
  E_r was off by 0.66 % of |E| there. Tool: `field2d_capacitance` with `template:
  "custom"` and an axisymmetric model returns `c_matrix_f` (F) and `energy_j` (J per
  V²) for the whole body and point values as `r_m`, `z_m`, `e_r_v_per_m`, `e_z_v_per_m`.
  Verified: spheres converge with h² (errors 2.2e-3, 6.7e-4, 1.9e-4), layered spheres
  (series connection) 3e-4, cylinder with insulating end faces 1.2e-4, plate capacitor with
  guard ring and lid against Maxwell's formula (Treatise §201) 7.6e-5, field between the spheres at five angles (poles
  included) 1e-3. Reference cases `field2d/custom-axisym-spheres-c` and
  `custom-axisym-cylinder-c`. **Not included:** a template of its own (the free model covers
  spheres, cylinders, discs). The app has calculated F4 axisymmetrically since A5 (see there). Near the axis the error of φ and E
  is larger (the weight 2π·r is small there, the order stays h²); a point on the axis
  needs a finer mesh.

### A3 Controlled sources and ideal operational amplifier (medium, about 2 days, role core-solver)

- **What:** new elements in the MNA solver: voltage-controlled voltage source (VCVS),
  voltage-controlled current source (VCCS) and ideal operational amplifier (nullor), plus an
  operational amplifier with finite gain and one pole as an interconnection.
  Schematic symbols and SPICE import (`E`, `G`) follow in a second step.
- **Why:** Measurement amplifiers and integrators (INA332 in the capacitive sensor, Rogowski integrator),
  in Jouleon also controllers and driver stages in custom circuits.
- **Contract:** new variants in the public `Element` enum are additive; the project format
  needs a new version with migration for saved schematics.
- **Verification:** inverting amplifier −R2/R1, integrator (ramp at DC voltage),
  difference amplifier with common-mode rejection from the resistor ratios,
  first-order low-pass at finite bandwidth.
- **Scope limit:** Issue #303 (singular matrix for loops of C and voltage sources) is a
  separate bug; an ideal amplifier output on a capacitance can trigger it, so solve
  #303 before or together with this.
- **Implemented (2026-12-11):** `ElementKind::Vcvs`, `Vccs` and `OpAmp` (nullor) in
  `jouleon_core::circuit`, plus `Circuit::op_amp_single_pole` (open-loop gain, GBW,
  output resistance, composed of elements). All analyses calculate them;
  `transient_simulate` accepts the kinds `vcvs`, `vccs` and `op_amp`. Reference cases
  `transient/opamp-integrator`, `opamp-difference-amplifier` and `opamp-single-pole-step`.
  Limits: no supply rails (no limiting, no slew rate; the
  ideal amplifier does not distinguish negative and positive feedback, so comparators and Schmitt triggers
  do not work). Schematic symbols, SPICE `E`/`G` and the project format are still open.
- **#303 solved (2026-12-11):** `transient_simulate` now calculates loops made only of capacitances, voltage sources, VCVS and the
  virtual short circuit of an ideal amplifier:
  capacitive divider on a source, partial capacitances of a capacitance matrix, differentiator
  and charge amplifier (the capacitive sensor). Initial values that do not fit the loop law,
  and steps of a source in the loop, balance the charges immediately. Reference cases
  `transient/capacitive-divider-sine`, `capacitive-divider-pulse` and
  `opamp-charge-amplifier`. Still not solved: a load capacitance directly at the output of an
  ideal amplifier whose output voltage is fixed through resistors (inverting
  amplifier; it works with `a_ol` and `gbw`), and a loop through an ideal switch
  (`r_on` = 0).

### A4 Measurement chain blocks (medium, about 2–3 days, role core-solver + interfaces)

- **What:** a module `jouleon_core::measurement` with two behavioural blocks that post-process
  a calculated signal:
  - **Sensor:** sensitivity, offset, bandwidth (one pole), noise over the bandwidth,
    linear range with clamping. Covers a shunt with amplifier, Hall and TMR sensor and
    current transformer as behaviour.
  - **Converter:** sampling rate, resolution and full scale, quantisation, sinc filter of
    order N with decimation, aliasing frequency.
  The template is `nilm-sensor` (same rights holder, same licence), generalised: no
  part names, all values as parameters.
- **Why:** What does the controller see of the inductor current? How much switching ripple aliases into the
  useful band at a given sampling? Is the resolution enough for the loss measurement? These are questions from
  power electronics, not only from NILM.
- **Rules:** `jouleon-core` has no random source as global state; the noise comes,
  as in `nilm-sensor`, through a passed sequence or a seed. Part values from
  datasheets do not enter the library without a source (rule 9); the blocks have only
  `example-*` defaults.
- **Verification:** the closed forms from the `nilm-sensor` tests (Sinc³ zeros at
  k·f_DATA, magnitude sinc(fT)³ and delay 1.5·T, fundamental after two low-passes), plus, new,
  the noise bandwidth of one pole π/2·f_bw and the quantisation noise LSB/√12.
- **Implemented:** `jouleon_core::measurement` with `Sensor` (sensitivity, offset, one pole
  with exact integration for piecewise linear inputs, noise as an exactly sampled
  Ornstein-Uhlenbeck process, input range and output rails), `Converter` (sinc of
  order 0 to 5 as moving averages over T, decimation, quantisation, noise, aliasing),
  `MeasurementChain` (chain, total noise after the filter, response) and `GaussianNoise`
  (seed, no global state). Tool `measurement_chain` for assistant and MCP; it also takes
  waveforms with variable step size from `transient_simulate`. Verified: magnitude
  sinc(fT)^N and delay N·T/2 in the time domain (N = 1 to 3), zeros, pole with phase,
  noise bandwidths f_data/2, f_data/3, 11/40·f_data, LSB/√12, fundamental and aliased
  ripple through the whole chain. Reference cases `measurement/sinc3-tone` and
  `current-sensor-ripple-alias`. With sensor noise the time step must be h ≤ τ/4 (otherwise
  the converter averages the linear interpolation of the noise and the result is too high; the
  physics review found up to a factor of 2.5); the tool then chooses the grid itself. **Not included:** aliasing at the modulator clock
  OSR·f_data (the sinc is modelled continuous in time), ratiometry, crosstalk and geometry of the
  CT220 (these stay in `nilm-sensor`); switching `nilm-sensor` to the Jouleon blocks is a
  separate step in the NILM project.

### A5 3D view of the 2D results (medium, about 2–3 days, role flutter-app; optional)

- **What:** a spatial view of an existing field result, without a new calculation:
  - plane model: cross-section extruded by the length `length_z`, field map on the
    end face, conductors as bodies;
  - axisymmetric model: cross-section rotated about the axis, with a cutaway (e.g.
    270°), field map on the cut faces;
  - rotate and zoom the camera, same colour scales and units as the 2D field map.
- **Implementation, three options:**

  | Way | State (checked 2026-12-11 on pub.dev) | Assessment |
  |---|---|---|
  | Own projection with `CustomPainter` and `drawVertices`, depth sorting of the triangles | no new dependency; this is how the app already draws the field map | **Recommended to start.** Runs everywhere (desktop, Android, web) and also in the PDF report. Limit: depth sorting instead of a depth buffer, visible with interpenetrating surfaces |
  | `flutter_scene` 0.24 (MIT) on Flutter GPU | according to the package page it runs on all platforms; before 1.0, breaking changes between minor versions; Flutter GPU must be enabled per platform; Windows and Linux release from Flutter 3.47.1 | Fallback if depth sorting is not enough. Try it for one day first |
  | `three_js` 0.3.0 (MIT, Dart port of three.js via ANGLE) | Linux only with Flutter below 3.27, several known bugs per platform | ruled out, the app needs Flutter 3.47 |

- **Rule:** The 3D geometry is display and is created in the app; all numbers come
  unchanged from the core.
- **Open:** whether Jouleon needs this view at all if the field lab keeps its own
  (decision 3 in section 8).
- **Implemented (2026-12-11):** `app/lib/src/widgets/field_3d_view.dart` with `CustomPainter`
  and `drawVertices`, without a new dependency. Toggle "2D | 3D" on all four field maps
  (templates, thermal, custom model, Gmsh). Plane: cross-section extruded by l_z (results
  per length refer to the size of the cross-section; unsuitable lengths are limited for the view to
  0.05–3 × cross-section and labelled accordingly), field map on the end faces, walls
  along the open edges in the colour of the adjacent triangle (the plane field does not change
  in z). Axisymmetric: rotated about the axis, 270°, field map on both
  cut faces, lateral surfaces in the colour of the adjacent triangle. "Hide surroundings"
  omits the regions that touch the outer boundary (edges on the axis
  do not count), so conductors and cores stand free. Back faces are discarded, the rest sorted by
  depth. Also F4 axisymmetric in the editor for custom models (capacitance of the
  whole body in F; the bridge calls the A2 functions, test against a spherical capacitor by Gauss
  in Rust and in Dart). Gmsh F4 stays plane. No measured-value display in 3D (values are in the 2D image).

### Order

A1 → A3 → A2 → A4 → A5. A1 to A3 do not depend on each other and could run in parallel.
A4 gets more complete with A3 (sensor with amplifier), but does not need it. Together about 9–11
agent days; a milestone of its own (proposal: "Measurement chain and field probe") only after the
decision.

## 5. Part B: the field lab as a separate application that uses Jouleon

### 5.1 Target picture

```
 Field lab (Android app, later the same pages in the browser)
 ├─ Kotlin shell, WebView                      stays
 ├─ HTML/CSS, operation, SVG schematics        stays
 ├─ three.js 3D views                          stay, in future draw real fields
 └─ Physics: JavaScript  ──replaced by──▶  nilm-lab-wasm (one WebAssembly module)
                                              ├─ nilm-sensor      measurement chains (CT220, capacitive sensor, ADS131M04)
                                              └─ jouleon-fem2d    fields: capacitances, B at the sensor location
                                                 jouleon-core
```

After that the app calculates nothing itself. What it displays is the same physics that runs in the
simulator (`nilm-sim`), in the estimation and in the tests.

### 5.2 How the field lab embeds Jouleon

| Way | How | Assessment |
|---|---|---|
| **Rust dependency on a Git tag** | `jouleon-fem2d = { git = "…/Jouleon", tag = "v2.13.0" }` in `nilm/` | **Recommended.** Live calculation in the app, fixed version, updates are deliberate. Jouleon is private: The CI of NILM_poc needs a deploy key with read access |
| Precomputed tables | Jouleon (CLI or MCP) calculates couplings and capacitances over a grid at build time, the app interpolates | simplest start without an access question; only for fixed geometry families, no free input |
| MCP at runtime | App talks to a Jouleon process | desktop only, no server on Android; ruled out for the app, stays for studies on the computer |

### 5.3 Work packages (details in NILM_poc #30)

| Package | Content | Needs Jouleon |
|---|---|---|
| B1 | Port the capacitive sensor chain to `nilm-sensor`, with C_p1 from the field solution instead of the series formula | no (values from the reference case) |
| B2 | Build the WebAssembly module `nilm-lab-wasm` (wasm-bindgen), CI step, measure size | no |
| B3 | CT220 and ADC side call the module instead of `ct220-physics.js` and `ads131m04.js` | no |
| B4 | Embed `jouleon-fem2d`; coupling T/A at the sensor location for real geometries | yes, best with A1 |
| B5 | Coax probe and capacitive sensor calculate capacitance and field live; 3D view draws the real field including the fringing field | yes, best with A2 |
| B6 | Deliver the same pages in the browser | no |

B1 to B3 can start immediately and do not depend on any Jouleon change. Estimated about
4–5 agent days for B1–B3, another 3–4 for B4–B6.

### 5.4 What this gives the NILM project

- One implementation of the measurement chain instead of two (JavaScript in the app, Rust in the simulator).
- The error in the capacitive sensor formula disappears at the source.
- Sensor placement with real geometry: trace with thickness, return conductor in the cable,
  neighbouring phase, shielding.
- The app stays small and independent of Jouleon releases.

## 6. A real 3D field solver: deliberately not part of the proposal

The strategy says in §6 "3D is deliberately not a goal" and in the risk table "3D explicitly
not planned". The proposal does not change that, for these reasons:

- **Effort:** A 3D eddy-current solver needs a tetrahedral mesher (the 2D mesher
  `spade` cannot do this; writing one would be a project of its own), edge elements instead of the
  current nodal elements, preconditioned iterative solvers and a solid geometry input.
  In my estimate this is more work than the current 2D module as a whole.
- **Computation time:** 3D models quickly reach millions of unknowns. The goal "seconds on
  laptop and tablet" (§6, §6.7) could not be kept.
- **Need:** The field lab cases are plane or axisymmetric. What is missing today
  (fringing field at the strip, finite plates) is solved by A2 in 2D.

If a case appears later that can be approximated neither as plane nor as axisymmetric
(e.g. a sensor at an angle above a trace corner), the pragmatic way is an external
3D solver as a separate program with file exchange, as Gmsh is today. Only Lukas decides on a change of
the strategy.

## 7. Risks

| Risk | Countermeasure |
|---|---|
| A3 touches the project format (new elements in the saved schematic) | Elements first only in the core and the tools, format version with migration as a separate step |
| Field probe on P1 elements is inaccurate at edges and corners | Smoothing, document the accuracy, reference cases away from edges; P2 elements are already listed as a later improvement in §6.3 |
| 3D view with depth sorting shows errors with nested bodies | Cutaway display with few convex parts; otherwise `flutter_scene` after a trial day |
| WebAssembly module in the field lab becomes large | Embed only `jouleon-fem2d` and `jouleon-core`, not `jouleon-ffi` (the whole web core is about 9.4 MB); measure the size in B2 |
| Private Jouleon repo in the CI of NILM_poc | Deploy key with read access, or the table way first |
| Two copies of the measurement chain physics (`nilm-sensor` and A4) | Build A4 as the general version; `nilm-sensor` then uses it and keeps only the part values |

## 8. Decisions for Lukas

1. **Split:** C as recommended, or everything in Jouleon (A), or leave Jouleon unchanged (B)?
   **Decided on 2026-12-11: C.**
2. **Jouleon packages:** which of A1 to A5, in which order, as a milestone of its own?
   **Decided on 2026-12-11: all five**, one PR each, in the order A1, A3, A2, A4, A5.
   A1 is implemented (`jouleon_fem2d::probe`, `points` on `field2d_extract_rl`,
   `field2d_capacitance` and `field2d_field_map`), A3 as well (`vcvs`, `vccs`, `op_amp` in the
   circuit solver and in `transient_simulate`), A2 as well (axisymmetric models in
   `field2d_capacitance`, template `custom`) and A4 (`jouleon_core::measurement`, tool
   `measurement_chain`).
3. **3D view in Jouleon (A5):** wanted, although the field lab keeps its own?
   **Decided on 2026-12-11: yes.**
4. **Embedding in the field lab:** Jouleon live as a Rust dependency (deploy key needed) or
   only precomputed tables first?
5. **Strategy:** Does "3D is deliberately not a goal" stay unchanged? (Recommended: yes.)

## References

- Strategy: [strategy.md §6](../strategy.md#6-electrodynamic-field-simulation-in-2d), risks §12
- Reference cases: [`tests/reference/field2d/`](../../tests/reference/field2d/README.md)
  (`feldlabor-round-wire-skin`, `feldlabor-wire-band-c`, `feldlabor-capsense-stack-c`)
- NILM_poc: `android-app/` (field lab), `nilm/crates/nilm-sensor` (measurement chain in Rust)
- Loops of capacitances and voltage sources in the circuit solver: #303 (solved)
- 3D in Flutter: [flutter_scene](https://pub.dev/packages/flutter_scene),
  [three_js](https://pub.dev/packages/three_js)
