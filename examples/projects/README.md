# Example projects

`.jouleon` projects for the in-app examples and the beta test (written in format version 11, with
the stored template schematic `study.schematic`; the studies and values are those of the former
versions 5, 7 and 8, see [`docs/project-format.md`](../../docs/project-format.md)). The stored
schematic is laid out by `jouleon_io::schematic::templates`; the test
`example_projects_carry_a_current_schematic` (`crates/jouleon-cli/tests/example_projects.rs`)
checks it, and `JOULEON_UPDATE_EXAMPLES=1 cargo test -p jouleon-cli --test example_projects`
rewrites them (then copy the files into the `input.project` of
`tests/reference/examples/*/case.json`). The app bundles copies in `app/assets/examples/` of the
repo [jouleon-app](https://github.com/jouleon/jouleon-app); `scripts/test-data.sh --sync --repo
../jouleon-app` updates them, and CI checks that they are equal. Except `full-bridge-dc-dc.jouleon`
(real SiC MOSFETs of the library) they use only generic `example-*` parts and the generic
`example-ferrite` core material (illustrative values, no real datasheet). All
numbers are SI, temperatures in °C; every study runs in the analytic mode (mode 1), except
`controlled-buck.jouleon`, the three `emc-*.jouleon`, `mains-rectifier.jouleon`,
`inverter-leg-temperature.jouleon`, `heatsink-warm-up.jouleon`, `hysteresis-buck.jouleon`, `cllc-frequency-control.jouleon`,
`dab-phase-control.jouleon` and the two `thyristor-bridge*.jouleon`, own circuits that run in the time domain.

The expected key results below come from independent Python oracles (NumPy/SciPy, no
Jouleon), not from running Jouleon. Each project with such results is also a reference case in
[`tests/reference/examples/`](../../tests/reference/examples/) (tool `evaluate_project`,
the file embedded unchanged; its oracle asserts that), so `jouleon check tests/reference`
and CI load and evaluate every example and compare these values (rel 1e-6).

## `buck-inductor.jouleon`

Synchronous buck 48 V → 12 V, 20 A, ΔI = 4 A (L = 11.25 µH), 200 kHz; two `example-si-100v`,
2 K/W case-ambient each, 40 °C. Inductor: `example-ferrite` in the size of `example-ee-core`,
N = 10, A_e = 83 mm², V_e = 6.142 cm³; copper foil winding
R_dc,20 = 3 mΩ, Dowell m = 4, h = 0.3 mm, porosity 0.8; R_th = 15 K/W to ambient.

Flux density B = L·i/(N·A_e): peak L·(I_out + ΔI/2)/(N·A_e) = 11.25 µH·22 A/(10·83 mm²) = 0.298 T,
68 % of B_sat = 0.440 T at the winding temperature, so the core does not saturate. The ripple
is ΔB = 0.0542 T; its amplitude ΔB/2 = 0.0271 T is inside the fit range. The one note is that the
core loss ignores the DC bias (B_dc = 0.271 T).

| Result | Expected |
|--------|----------|
| HS conduction / switching | 0.49984 W / 7.5264 W, T_j = 60.066 °C |
| LS conduction / switching | 1.35906 W / 0, T_j = 43.398 °C |
| inductor core (iGSE, triangle flux) | 0.029749 W |
| inductor winding (DC + Dowell harmonics, ρ(T) in δ) | 1.46318 W at T_winding = 62.394 °C |
| total loss | 10.8782 W |
| efficiency P_out/(P_out + P_loss), P_out = 240 W | 0.95664 |

Oracles: `tests/reference/topology/buck_oracle.py` (devices, as `topology/buck-48v-12v-20a-si`)
and the analytic inductor model of `tests/reference/transient/buck-mode3-inductor-ccm/oracle.py`.

## `half-bridge.jouleon`

DC-DC half bridge (buck mode) 800 V → 400 V, I_L = 20 A, ΔI = 8 A, 50 kHz; two
`example-sic-1200v`, 1 K/W case-ambient each, 40 °C (operating point of
`topology/half-bridge-dcdc-d05`).

| Result | Expected |
|--------|----------|
| HS conduction / switching | 5.92962 W / 14.5 W, T_j = 67.580 °C |
| LS conduction / switching | 5.52174 W / 0 (ZVS), T_j = 47.454 °C |
| total loss | 25.9514 W |
| efficiency, P_out = 8 kW | 0.99677 |

Oracle: `tests/reference/topology/half_bridge_oracle.py`.

## `b6-heatsink.jouleon`

Two-level B6 inverter, 600 V, Î = 100 A, m = 0.8, cos φ = 0.85, 16 kHz; 6 IGBT + 6 diode
positions of `example-igbt-1200v-100a` (temperature-dependent example data) on one heat sink
R_sa = 0.1 K/W at 45 °C; IGBT R_jc = 0.3 K/W + R_cs = 0.1 K/W, diode 0.5 + 0.15 K/W (the setup
of `topology/b6-shared-heatsink-tc`).

| Result | Expected |
|--------|----------|
| each IGBT: conduction / switching | 44.690 W / 25.462 W, T_j = 124.968 °C |
| each diode: conduction / recovery | 11.117 W / 5.2417 W, T_j = 107.540 °C |
| heat sink | 96.907 °C |
| total loss | 519.069 W |
| efficiency, P_out = (3/2)·(m·V_dc/2)·Î·cos φ = 30.6 kW | 0.98332 |

Oracle: `tests/reference/topology/b6-shared-heatsink-tc/oracle.py` (losses at each junction
temperature by quadrature, 25-node thermal network).

## `user-component.jouleon`

Format version 7 with an **embedded component**: the high side uses `example-user-si-100v`,
stored in the project's `components` section the way a part from the datasheet import is
stored (a copy of the generic `example-si-100v` values with an `example` source, no real
datasheet); the low side uses the built-in `example-si-100v`. Operating point and cooling of
`topology/buck-48v-12v-20a-si`: buck 48 V → 12 V, 20 A, ΔI = 4 A, 200 kHz, 2 K/W case-ambient
each, 40 °C.

| Result | Expected |
|--------|----------|
| HS conduction / switching | 0.49984 W / 7.5264 W, T_j = 60.066 °C |
| LS conduction / switching | 1.35906 W / 0, T_j = 43.398 °C |
| total loss | 9.38530 W |

Oracle: `tests/reference/topology/buck_oracle.py` (case `topology/buck-48v-12v-20a-si`). The
test `example_user_component_evaluates_like_the_builtin_part` in
`tests/golden.rs` of jouleon-io checks these values and that the embedded part gives the
same result as the built-in one. Open it with `jouleon_io::ProjectDocument::from_json`;
`Project::from_json` refuses a file with embedded components so that they are not lost.

## Format version 8 examples (Jouleon 2.0)

These three files show the version-8 sections (`SCHEMA.md` of jouleon-io). They are not
reference cases yet; `tests/` of jouleon-io loads them, checks the byte-stable round trip
and runs them.

### `buck-drive-cycle.jouleon` (simulation mode 4)

The buck of `buck-inductor.jouleon` (without inductor) on a shared heat sink (R_sa = 1 K/W,
C_sink = 150 J/K, R_cs = 0.3 K/W per switch) driven by a generic 10-minute load cycle: load
current 5 … 30 A and ambient 25 … 33 °C every 30 s, linear interpolation, h = 0.5 s
(`jouleon_io::evaluate_mission`). The cycle is illustrative, not a standardised drive cycle.
Test: `tests/mission.rs` of jouleon-io (`drive_cycle_example_runs`); the steady state of a
constant profile equals the mode-1 result (same file).

### `buck-optimizer.jouleon` (optimizer)

Buck 48 V → 12 V, 30 A with L = 10 µH fixed, two `example-si-100v`, 2 K/W, 40 °C. The
`optimizer` section minimises the total loss over f_sw ∈ [16 kHz, 200 kHz] with T_j ≤ 125 °C
(`jouleon_io::optimize`). Ripple loss falls with f_sw, switching loss rises: at constant T_j
the optimum is f* = (R·k²·I_ref·V_ref / (6·(E_on + E_off)·I·V_in))^(1/3) ≈ 21.09 kHz with
k = (V_in − V_out)·D/L (derivation in `tests/optimize.rs` of jouleon-io, which checks it
and that the coupled optimum agrees with a dense sweep within one step).

### `buck-inductor-design.jouleon` (magnetics design inputs)

The buck of `buck-inductor.jouleon` with a design for its inductor: generic `example-ee-core`
(A_e = 83 mm², l_e = 74 mm), `example-ferrite` (μ_r = 2000), N = 10, gap 1.33 mm with
fringing, round wire 2.1 mm (2.2 mm insulated, 2 layers of 5 turns), so J_rms = 5.8 A/mm².
L ≈ 11.2 µH from the reluctance model (`jouleon_io::evaluate_magnetics_design`; checked
against the hand formula in `tests/v8.rs` of jouleon-io); T ≈ 64.1 °C from McLyman's
surface model. The stored loss balance (mode 1) models the same winding:
R_dc,20 = ρ20·N·MLT/A_cu = 2.788 mΩ, the designer's Dowell model (2 layers,
h = (√π/2)·d, η = 5·h/h_w), and R_th = 16.67 K/W = ΔT/P of the design point
(`src/magnetics.rs` of jouleon-io tests).

## v2.3.0 template examples (format 11)

`boost-converter`, `dab-800v-400v`, `flyback-converter`, `push-pull-converter`,
`cllc-converter` and `bidirectional-cll` are the default
projects of their templates (values of the template registry, `example-*` parts) with a name;
the stored schematic is the layout of the study, the flyback result has the RCD clamp as its own
row. They are not reference cases yet (no independent oracle for them in
`tests/reference/examples/`; a verification task).

### `full-bridge-dc-dc.jouleon` (real parts, since v3.10.0)

Isolated phase-shifted full bridge 800 V → 400 V, 25 A (10 kW), 100 kHz, n = 1.6, L_lk = 5 µH,
ΔI = 5 A. Primary switches G3R40MT12K (1200 V), synchronous rectifier G3F25MT06K (650 V), both
SiC MOSFETs of Navitas from the built-in library, 2 K/W case-ambient each, 40 °C. The primary
blocks 800 V, the rectifier V_in/n = 500 V, both without overshoot (an ideal circuit: a real converter
needs a clamp or more margin at the rectifier). The semiconductor losses are
61.1 W (T_j up to 62 °C); transformer, filter inductor and capacitor losses are not included.
Checked against a calculation from the oracle's currents and the datasheet values
(`crates/jouleon-cli/tests/example_projects.rs`).

## `controlled-buck.jouleon` (digital controller as a script, format 14)

Own circuit: synchronous buck 48 V → 12 V, 200 kHz, L = 4.7 µH, C = 200 µF, two
`example-si-100v`, 2 K/W case-ambient each, 40 °C. A PID controller in a Rhai script
(`study.analysis.controller`, see [`docs/project-format.md`](../../docs/project-format.md))
measures the output voltage once per PWM period and sets the duty cycle one period later. At
2 ms a switch connects a second 1.2 Ω load, so the load steps from 10 A to 20 A: the output
voltage dips by about 0.7 V and returns to 12 V. Before the step and at the end the duty cycle
is the volt-second balance V_in·D = V_ref + I·r_on (`crates/jouleon-cli/tests/example_projects.rs`).
The controller of your own design goes into `control(m, p)`.

## `emc-half-bridge.jouleon` (conducted emission)

Own circuit: half bridge at 400 V with 15 A and 100 kHz behind an artificial network of 50 µH per
line, two input capacitors with ESR and ESL, 4.7 nF from each line to the reference and 100 pF from
the switching node to the heat sink. The EMC analysis (`study.analysis.emc`) uses real edges with
`example-detailed-sic-1200v`, 10 Ω at the gate and 10 nH of stray inductance, and compares with
CISPR 11 group 1 class A. There is no filter, so the disturbance voltage is about 35 dB above the
limit. With the MOSFET of the reference case `emc/half-bridge-5uh` the levels agree with ngspice
within 0.25 dB (`crates/jouleon-cli/tests/example_projects.rs`).
For the estimate of the radiated emission (`study.analysis.emc.radiated`) the project names a cable of
1.5 m, without a current, and limits for 1 m, 3 m and 10 m: the result is the allowed common-mode current.

## `emc-half-bridge-filter.jouleon` (EMC filter)

The half bridge above with the filter that the filter assistant of the page "EMC" draws for at most
50 nF from each line to the reference, the 4.7 nF of the converter included: two equal stages, each with 1 µF between the lines, two inductors of 1.5 µH, a common-mode choke with
`example-mnzn-5000` and 22 nF from each line to the reference, and a damping branch of 2.2 Ω and
5.6 µF. The smallest margin to CISPR 11 group 1 class A goes from about -48 dB (average) to +12 dB in
the new calculation with the same real edges.
The project also calculates the losses of the chokes and of the capacitors between the lines
(`study.analysis.passives`). All values of the filter are generic; the parasitic values are assumptions.

## `emc-isolated-bridge.jouleon` (isolated converter)

Own circuit: full bridge at 400 V and 100 kHz with a 2:1 transformer, diode rectifier, 30 µH and an 8 Ω
load whose return is at the reference. 80 pF between the windings (`c_winding`) and 100 pF from each
switching node to the heat sink let the common-mode current flow. No filter: a starting point for the
filter assistant. A bridge with a transformer agrees with ngspice in the tests of `jouleon-core`
(`tests/emc_real_edges.rs`).

## `mains-rectifier.jouleon` (harmonics of the mains current)

Own circuit: bridge rectifier at 230 V and 50 Hz with 0.5 Ω and 1 mH in the line, 220 µF and 300 Ω. The
capacitor draws the current in short pulses: at 340 W the power factor is only 0.53 although cos φ₁ is
almost 1, and the THD (relative to the fundamental) is 160 %. The page "Plot" shows the spectrum of
`I(L1)`, and under "Power" the voltage `V(ac)` and the current `I(L1)` next to the limits of
IEC 61000-3-2. An own integration in Python gives the same values within 0.3 %
([`tests/reference/emc/mains-rectifier`](../../tests/reference/emc/mains-rectifier/)).

## `inverter-leg-temperature.jouleon` (junction temperature over time)

Own circuit: phase leg at ±300 V with 10 kHz sine PWM and 50 Hz output, two `example-igbt-1200v-100a`, 4 Ω and
an inductor of 2 mH that saturates softly (30 % less at 80 A). The heat sink is drawn in the schematic: 0.1 K/W
(IGBT) and 0.2 K/W (diode) from each case to the sink, 0.25 K/W and 400 J/K from the sink to 40 °C. The project
calculates the junction temperatures over three output periods (`study.analysis.junction_over_time`), started
in the steady state: about 80 W of losses, the sink at 60 °C, each IGBT at 74 °C on average, between
68 °C and 84 °C in every output period. The page "Plot" shows them as `T(S1)`, `T(S1.diode)`, … The conduction losses
agree with the application-note formula for sine PWM and the mean temperatures with the drawn resistances
(`crates/jouleon-cli/tests/example_projects.rs`).

## `heatsink-warm-up.jouleon` (thermal network alone)

Own circuit without a circuit: a heat source of 40 W, a plate of 20 J/K, 0.3 K/W to a heat sink of 400 J/K and 1.2 K/W
to 25 °C. A transient over one hour shows `T(plate)` and `T(sink)`: the plate leads the sink by 11 K after half a
minute, and both settle at 85 °C and 73 °C with a time constant of 504 s. Closed form in
[`tests/reference/thermal/heatsink-warm-up`](../../tests/reference/thermal/heatsink-warm-up/).

## `hysteresis-buck.jouleon` (hysteresis control)

Own circuit: synchronous buck 48 V → 12 V with 4.7 µH, 10 A and a load step to 20 A. Two comparators call the script when the inductor
current reaches the upper or the lower limit, 8 A apart, and the script switches the leg at once
(outputs of the kinds `state` and `level`). A voltage controller moves both limits. The switching frequency follows from the circuit:
f = V_out·(V_in − V_out)/(L·ΔI·V_in) = 239 kHz (`tests/v21.rs` of jouleon-io).

## `cllc-frequency-control.jouleon` (frequency control)

Own circuit: the CLLC resonant converter at 400 V → 380 V. A PI controller sets the switching frequency of the primary bridge between
140 kHz and 250 kHz; the synchronous rectifier follows the current. A load step from 60 Ω to 40 Ω shows the closed loop.

## `dab-phase-control.jouleon` (phase-shift control)

Own circuit: dual active bridge 800 V → 400 V, 100 kHz. A PI controller sets the phase of the secondary bridge. The load steps from
25 Ω to 16.7 Ω. In the settled state the phase shift φ satisfies
P = n·V₁·V₂·φ·(1 − 2φ)/(f·L) with φ in periods and L on the primary side.

## `thyristor-bridge.jouleon` and `thyristor-bridge-three-phase.jouleon` (line commutation)

Own circuits: fully controlled thyristor bridges at the 230 V, 50 Hz mains with 0.3 mH in each line, a smoothing inductor and a
resistor. The firing angle (45° and 30°) is entered at `T1`; the others follow. The mean output voltage is
V_d = V_d0·cos α − k·f·L_s·I_d − 2·V_T with V_d0 = 2·V̂/π and k = 4 for one phase, V_d0 = 3·√3·V̂/π and k = 6 for three phases: the
second term is the commutation notch, V_T the on-state voltage of a thyristor.
