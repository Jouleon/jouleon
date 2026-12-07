# Cross-simulator comparison and benchmarking (xsim)

Compares the **Jouleon kernel** (`jouleon-core`, driven through the CLI `jouleon transient`,
tool `transient_simulate`) with established command-line simulators on Linux:

| Tool | Version tested | How it runs | Solver used |
|---|---|---|---|
| Jouleon | workspace build | `jouleon transient input.json` | MNA, trapezoidal/BDF2, LTE step control, dense LU |
| ngspice | 42 | `ngspice -b deck.cir` | SPICE MNA, trapezoidal, Newton, KLU sparse LU |
| OpenModelica | 1.27 + MSL 4.0.0 | `omc build.mos` then `./Case` | Modelica DAE → C code, DASSL (BDF, variable order) |
| Julia + ModelingToolkit | Julia ≥ 1.9, MTK 9/10 | `julia case.jl` | acausal model → `mtkcompile`/`structural_simplify`, Rodas5P |

Only the kernel is compared: no Flutter app, no AI, no GUI tools. Everything runs headless on
Linux (Ubuntu 24.04), locally or in the manual GitHub workflow `xsim.yml`.

## Strategy

### 1. One netlist, translated to every tool

Each case in [`cases/`](cases) is a netlist in the input schema of `transient_simulate` (the single
source of truth). Adapters in [`xsim/tools/`](xsim/tools) translate it mechanically:

| Jouleon element | ngspice | Modelica (MSL 4.0.0) | ModelingToolkit |
|---|---|---|---|
| `resistor` | `R` | `Basic.Resistor` | `Resistor` (MTK DSL, [`julia/XsimComponents.jl`](julia/XsimComponents.jl)) |
| `capacitor` + `v0` | `C … IC=v0` | `Basic.Capacitor(v(start=v0, fixed=true))` | `Capacitor`, `u0: C.v => v0` |
| `inductor` + `i0` | `L … IC=i0` | `Basic.Inductor(i(start=i0, fixed=true))` | `Inductor`, `u0: L.i => i0` |
| `voltage_source` / `current_source` (dc, step, pulse, sine) | `V`/`I` with `DC`, `PULSE`, `SIN` | `Sources.Constant/Step/Pulse/Sine…` | `VSource`/`ISource` with `ifelse` expressions |
| `switch` with PWM `gate` (`f_sw`, `duty`, `phase`, `t_dead`, `complementary`) | `S` + `SW` model (ron, roff, vt = 0.5) + `PULSE` gate | `Ideal.IdealClosingSwitch` + `BooleanPulse` | `PwmSwitch` (registered `gate_r(t)`), `tstops` at every edge |
| `diode` (`v_f0`, `r_on`, `r_off`, piecewise linear) | `B` current source, i = v/r_off + max(v − v_f0, 0)/r_on | `Ideal.IdealDiode` (Ron, Goff = 1/r_off, Vknee = v_f0) | `Diode`: same `ifelse` characteristic (**untested**) |
| `igbt` (`v_ce0`, `r_on`, `r_off`, gate as the switch) | `B` source, conducts only while the gate source is above 0.5 V | `IdealDiode` (Vknee = v_ce0) in series with an `IdealClosingSwitch` on the gate pulse | `Igbt` (**untested**) |
| `transformer` (winding 1, `turns`, `l_m`, `r`, `l_leak`, `i0`) + `winding` (windings 2 … 4, `transformer` names winding 1) | one `L` per winding with the inductance matrix of the kernel's T model, L_kj = L_m n_k n_j + δ_kj L_σk, and a `K` card per pair (k_kj = L_kj/√(L_kk L_jj)); series `R` for r | `Basic.M_Transformer` (N windings, packed inductance matrix), series `Basic.Resistor` | `Winding` components with mutual voltages tied by equations (**untested**) |
| `initial_state: element_ic` | `.tran … uic` | fixed start values | `u0` |
| current probe | 0 V sense source in series | element `i` | element `i` |

Translating from one file rules out "different circuit" errors and makes new cases cheap: write
one JSON file, every tool gets it. Families (e.g. `rc-ladder`) generate circuits of growing size.

**PWM gates.** `xsim.cases.gate_window` is the one definition of the kernel's gate (`Pwm::is_on`): the
period starts at `phase`·T, the gate is on in [`phase`·T + `t_dead`, `phase`·T + `duty`·T) (complementary:
[`phase`·T + `duty`·T + `t_dead`, `phase`·T + T)) and the signal is periodic, also for t < `phase`·T.
ngspice (PULSE), Modelica (BooleanPulse) and Julia get start time, width and period of that window;
a window that wraps around the period start (e.g. a complementary gate with phase > 0) is translated
as the inverse of the pulse of its off-window (ngspice `PULSE(1 0 …)`, Modelica `IdealOpeningSwitch`).

**Transformer in Jouleon.** The tool `transient_simulate` (and so the `jouleon transient` command used for
every other case) takes only two-terminal elements, although the kernel has `Transformer` / `Winding`
elements. For a case with a transformer the Jouleon adapter ([`xsim/tools/jouleon_spice.py`](xsim/tools/jouleon_spice.py))
writes the circuit as a SPICE netlist (`K` coupling, importer mapping documented in
`crates/jouleon-io/src/spice.rs`), places it with `jouleon schematic --from-spice` and simulates it with
`jouleon schematic --simulate`, which is the same `Circuit::switching_transient` call with the same options.
Only the simulate command is timed. A switch gate without dead time is the only gate the import takes.

### 2. Independent references

- **Analytic** where a closed form or an exact linear-ODE solution exists
  ([`xsim/references.py`](xsim/references.py): RC step, RLC ring-down, Cauer ladder by
  eigen-decomposition). These judge every tool, Jouleon included, and never use a simulator
  (AGENTS.md rule 5).
- **Consensus** otherwise: each tool is compared with the point-wise median of the *other* tools.
  With three independent simulators, one outlier cannot move the reference.

### 3. Equal solver settings

Every tool gets the same `rel_tol` (default 1e-6), `abs_tol` (1e-9) and maximum step `dt_max` of
the case, and reports on the same uniform grid (`grid_points`). Tool output is interpolated
linearly onto that grid. ngspice does not store t = 0 under `uic`; grid points before its first
time point are left out (not counted as error).

### 4. Metrics

- **Accuracy**: `max_k |y_k − ref_k| / max_k |ref_k|` per probe over the grid.
- **Run time** (median of `--repeat` runs):
  - *total wall*: the whole command-line run as a user sees it (process start, parse, solve,
    output);
  - *solve*: what the tool reports for the numerical work alone: ngspice "Transient analysis
    time", OpenModelica `simulation` from `-lv=LOG_STATS` (translation + C compilation reported
    separately as *build*), Julia warm `solve` in a running session (first solve incl. JIT reported
    separately). Jouleon has no separate start-up cost worth splitting off, so *solve = total*.
  - **Solver statistics**: accepted/rejected steps (Jouleon, Julia), time points and Newton
    iterations (ngspice), steps, f and Jacobian evaluations (OpenModelica).
- **Scaling**: `rc-ladder-N` with N = 10, 100, 1000 (21 to 2001 elements) and the same 1000 time
  steps shows how the linear solve scales with circuit size.

Fairness notes: OpenModelica and Julia pay a fixed compile cost (seconds to minutes) that pays
off for long runs and parameter sweeps; the report therefore shows build/JIT and solve separately.
Timings depend on the machine: compare tools within one report, not across machines.

### 5. Expected values in the report

The report lists, per case, the input (circuit description) and a table of **expected vs.
simulated values** at check points (25 %, 50 %, 100 % of `t_stop` and the point of the largest
Jouleon deviation), with the allowed deviation and ✓/✗ for every tool. Cases can also carry
explicit closed-form `checks` (e.g. the buck's average output voltage
V_out = D·V_in·R/(R + R_on) and the sampled inductor ripple), each with its derivation in
`source`; they are evaluated for every tool. `"expected": "reference"` takes the value from the
case's analytic reference instead of a constant (rc-ladder). The full curves (expected and every tool) are in
`<case>.csv`.

### 6. Gate

`run.py` exits with 1 if the Jouleon kernel errors, misses a case tolerance (analytic cases
1e-3, converter consensus 1e-2) or fails an explicit `check`. Failures of the other tools are reported but do not fail the run.

### 7. Performance baseline (regression gate)

`run.py --baseline <results.json>` compares the Jouleon wall time (`total_wall_s`) of every case with a
stored `results.json` and fails the run (exit 1, table in the console and in `report.md`) when a case is
more than `--baseline-factor` (default 1.5) slower. Improvements, new cases and cases that errored on either
side are only listed. Wall times of short runs are dominated by process start and timer noise, so a case is a
regression only if it is above the factor **and** more than `--baseline-slack-ms` (default 10 ms) slower, and
cases where both times are below `--baseline-floor-ms` (default 20 ms) are not judged (status `noise`). Only
meaningful for results from the same machine class: the committed baseline is for the GitHub runner,
`baselines/ubuntu-latest.json`, so locally compare against a baseline you recorded yourself:

```bash
python3 benchmarks/xsim/run.py --tools jouleon --repeat 5 --out /tmp/before     # on the old code
python3 benchmarks/xsim/run.py --tools jouleon --repeat 5 --baseline /tmp/before/results.json
```

The detection is unit-tested with synthetic results (`tests/test_xsim.py`, `BaselineTests`); no delay hook
exists in the product code. The workflow passes the baseline automatically if the file is committed and
skips the gate otherwise.

**Refreshing `baselines/ubuntu-latest.json`.** Only on purpose, never to silence a regression: start the
workflow (Run workflow or label `ci:xsim`), download artifact `xsim-results`, copy its `results.json` to
`benchmarks/xsim/baselines/ubuntu-latest.json` and commit it on its own with the reason in the message
(for example "kernel got faster in K1" or "runner image changed"). Keep only the Jouleon rows if the file is
large (the gate reads `cases[].tools.jouleon` only). The file must come from a GitHub run, not from a
developer machine.

Heavy cases (`rc-ladder-10000`) run only when named (`--cases rc-ladder-10000`) or with `--heavy`, with
`--heavy-timeout` (default 900 s) per tool command and one repetition. The process group of a tool that
exceeds the limit is killed and the tool is reported as `timeout after … s`; a Jouleon failure of a heavy case
(timeout, memory, input limit) is printed as a warning and does not fail the gate (it tracks what the kernel
cannot do yet), an accuracy miss of a finished run does. `--mem-limit-gb` sets an address-space limit per
tool command.

## Cases

| Case | What it checks | Reference | Tolerance |
|---|---|---|---|
| `rc-step` | first-order step, current and voltage | closed form | 1e-3 |
| `rlc-ringdown` | under-damped oscillation (phase and amplitude error of the integrator) | closed form | 1e-3 |
| `cauer-thermal` | stiff 4-stage thermal Cauer ladder (τ = 0.5 ms … 5 s) as electrical analogue | exact eigen solution | 1e-3 |
| `sync-buck` | synchronous buck start-up, 800 switching events, ideal-ish switches | consensus | 1e-2 |
| `diode-buck` | asynchronous buck start-up: PWM switch + piecewise linear freewheeling diode (V_F0 = 0.5 V), 400 diode turn-on/off pairs; checks: V_out, inductor ripple | consensus + closed-form checks | 1e-2 |
| `igbt-half-bridge` | two IGBT/diode half-bridge legs with R-L loads, 2 µs dead time, phase 0.1 / 0.25, wrapping gate windows; leg A carries positive current (S1 + D2), leg B negative (S2 + D1); checks: mean current (dead-time effect on D_eff) and ripple of both legs | consensus + closed-form checks | 1e-2 |
| `flyback` | two-winding transformer (L_m, leakage, N2/N1 = 0.5), switch, diode, RC snubber; start-up to 15.3 V; checks: V_out, output ripple | consensus + closed-form checks | 1e-2 |
| `transformer-4w` | four-winding transformer with winding resistance, three loaded secondaries, 20 kHz drive; checks: steady-state amplitudes from phasors | consensus + closed-form checks | 1e-2 |
| `rc-ladder-{10,100,1000}` | scaling of run time with circuit size | exact eigen-decomposition (`references.rc_ladder`) | 1e-3 |
| `rc-ladder-10000` (heavy) | 20 001 elements, 10 002 unknowns, same 1000 steps | as above (ladder cut at 240 sections, equal to 1e-15) | 1e-3 |

Waveform probes are voltages and the continuous currents of inductors and windings. Currents of
switches, diodes and IGBTs and switch-node voltages jump at the switching events, and a grid point that
falls exactly on an event takes the value before the event in one tool and after it in another, so they
are not used as probes (the diode and IGBT currents enter through the inductor currents and the checks).

## Running it

```bash
# Once (Ubuntu 24.04, needs sudo + internet): ngspice, OpenModelica + MSL, Julia + MTK
benchmarks/xsim/setup-linux.sh
#   or, where build.openmodelica.org / julialang.org are blocked (e.g. the Claude cloud sandbox):
benchmarks/xsim/setup-linux.sh --conda /opt/xsim && source /opt/xsim/env.sh

cargo build --release -p jouleon-cli
python3 benchmarks/xsim/run.py                                   # all cases, every installed tool
python3 benchmarks/xsim/run.py --cases rc-step sync-buck --tools jouleon ngspice --repeat 5
python3 benchmarks/xsim/run.py --cases rc-ladder-10000 --heavy-timeout 600   # heavy case, opt-in
python3 -m unittest discover -s benchmarks/xsim/tests                       # translators and references, no simulator
```

Output in `benchmarks/xsim/results/` (git-ignored): `report.html` (interactive: every probe as a
time signal with the expected curve and all simulators, a deviation chart below it, simulators
can be shown or hidden, drag to zoom the time axis, tooltips with all values; self-contained, opens
offline), `report.md`, `results.json`, one CSV per case
with the reference and every tool on the grid, and under `work/` every generated deck, model and
script with the tool logs (to re-run a single tool by hand).

Environment variables: `JOULEON_BIN` (CLI binary, default `target/release/jouleon`),
`XSIM_MSL_DIR` (MSL directory when OpenModelica has no library installed), `XSIM_JULIA`,
`XSIM_JULIA_PROJECT` (Julia binary and project, default `benchmarks/xsim/julia`).

CI: workflow **Cross-simulator benchmark** (`.github/workflows/xsim.yml`), Linux only, started by
hand (Run workflow, optional case list and repeat count) or by the PR label `ci:xsim`. It never
runs on push or on normal PR events, so it costs nothing unless started. The report lands in the
job summary and as artifact `xsim-results`. If `benchmarks/xsim/baselines/ubuntu-latest.json` exists it is
used as `--baseline` (performance gate, section 7). Julia is best effort: if it or the ModelingToolkit
packages do not install, `julia-mtk` is skipped or its cases are listed under *Errors*; only Jouleon failures
(and performance regressions) fail the job. Start the workflow by hand once per release before the tag
([docs/releasing.md](../../docs/releasing.md)).

## Known limits

- Translators cover R, C, L, V/I sources (dc, step, pulse, sine), PWM switches, diodes, IGBTs (with
  `phase`/`t_dead`) and transformers with 2 to 4 windings. Switches, diodes and IGBTs need `r_on > 0`
  (ngspice B source, Modelica); `pwl` sources stop with a clear message.
- **Kernel input limit.** `transient_simulate` accepts at most `MAX_ELEMENTS` = 10 000 elements
  (`crates/jouleon-ai/src/tools/circuit.rs`, also `maxItems` of the schema). `rc-ladder-10000` has 20 001, so
  Jouleon reports `circuit.elements: needs 1 to 10000 elements, got 20001` and the case currently runs
  with ngspice and OpenModelica only. Raising the limit (and replacing the dense LU, K1) is needed
  before the kernel can be measured at N = 10 000; the dense LU would need 10 002² · 8 B = 800 MB for the
  matrix alone and, extrapolated from N = 100 (0.15 s) and N = 1000 (13.7 s), hours for 1000 steps.
- The transformer reaches the kernel through the SPICE import (see above): timings of `flyback` and
  `transformer-4w` include nothing but the simulate command, but the netlist the kernel sees is the
  importer's reading of the K-coupled inductors (k = 1 form with explicit leakage).
- The Julia/MTK translators for diode, IGBT, transformer and the phase/dead-time gates were written
  **without a Julia installation and are untested** (the generated scripts were only checked to be
  well-formed text). The diode and IGBT are `ifelse` characteristics that MTK evaluates without event
  detection, and the transformer relies on structural simplification solving the linear system for the
  winding current derivatives; expect to adjust them on the first run with MTK 10 (K5). The adapter was reviewed against the current MTK 10 API (`System`, `mtkcompile`, `unknowns`, `t_nounits`, `@mtkmodel`/`@extend`, `extend` + `@unpack` as in the MTK standard library, `ODEProblem(sys, [], tspan; jac, sparse)`) and selects the MTK 8/9/10 names at run time; no change was needed, but it is still unrun.
- Julia 1.9 (the newest Julia on conda-forge, used in the Claude cloud sandbox) resolves only
  ModelingToolkit 8.76. With it the `sync-buck` DAE (switch current as algebraic unknown) stalls at
  t = 6 µs (Rodas5P, Rodas4, FBDF all hit maxiters), and `rc-ladder-1000` does not finish the
  model build within 30 min. The GitHub workflow installs the current Julia/MTK 10; check there
  before drawing conclusions about MTK.

## Next steps (not in this version)

1. Templates of `periodic_steady_state` (mode 3) against ngspice long runs.
2. **Electro-thermal coupling** (losses ↔ T_j) against a Modelica model with a `HeatPort`.
3. **Larger scaling** (N = 10 000) once the kernel has a sparse LU and takes 20 001 elements; the baseline gate (section 7)
   catches performance regressions.
4. **2D field solver** (`jouleon-fem2d`) against command-line FEM codes (Elmer, GetDP + Gmsh) in
   a separate family.
