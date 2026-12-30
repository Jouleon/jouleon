# Cross-simulator comparison and benchmarking (xsim)

Compares the **Jouleon kernel** (`jouleon-core`, driven through the CLI `jouleon transient`,
tool `transient_simulate`) with established simulators on Linux, all run from the command line:

| Tool | Version tested | How it runs | Solver used |
|---|---|---|---|
| Jouleon | workspace build | `jouleon transient input.json` | MNA, trapezoidal/BDF2, LTE step control, sparse LU (KLU-style) |
| ngspice | 42 | `ngspice -b deck.cir` | SPICE MNA, trapezoidal, Newton, KLU sparse LU |
| OpenModelica | 1.27 + MSL 4.0.0 | `omc build.mos` then `./Case` | Modelica DAE → C code, DASSL (BDF, variable order) |
| Julia + ModelingToolkit | Julia ≥ 1.9, MTK 9/10 | `julia case.jl` | acausal model → `mtkcompile`/`structural_simplify`, Rodas5P |
| [GeckoCIRCUITS](https://github.com/geckocircuits/GeckoCIRCUITS) | commit `bb07d416` (2026-02), Java 21 | `java GeckoBatch circuit.ipes …` (batch driver [`gecko/GeckoBatch.java`](gecko/GeckoBatch.java)) on an Xvfb display | nodal analysis, trapezoidal, **fixed time step**, dense LU |

Only the kernel is compared: no Flutter app, no AI. Everything runs without a visible window on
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

**GeckoCIRCUITS** (simulator for power electronics in Java, GPL-3.0) has a graphical interface and no
command-line mode. The adapter ([`xsim/tools/geckocircuits.py`](xsim/tools/geckocircuits.py)) writes a circuit
file (`.ipes`), and the driver opens and simulates it through the program's scripting interface. The program
stays external: `setup-linux.sh` builds it from a pinned commit, nothing of it is stored in this repository or
linked into Jouleon.

| Jouleon element | GeckoCIRCUITS |
|---|---|
| `resistor`, `inductor` + `i0`, `capacitor` + `v0` | the same component with its initial value |
| `voltage_source` / `current_source` | constant or sine source (`step` and `pulse` stop with a clear message, no case uses them) |
| `switch` | ideal switch (r_on, r_off) with a gate block |
| `diode`, `igbt` | the program's diode and IGBT: piecewise linear with forward voltage, r_on, r_off, as in the kernel |
| PWM `gate` | comparator sin(…) > cos(π·width/T): the program's own rectangle source adds up a triangle step by step and drifts where the period is no multiple of the step it needs |
| `transformer` + `winding` | one coupled inductor per winding and one coupling block per pair, values of the ngspice deck; series resistor for r |
| probes | voltmeter or ammeter block connected to a scope, which makes the program record the signal |

The program labels its first step (0 to dt) with t = 0 and lets a gate signal act one step later. The adapter
corrects this fixed offset of one step (derivation in its module text); otherwise the comparison would show
the offset and not the error of the solver. In a circuit with gates every switch is off during the first step.
The correction then needs a circuit that stays idle without its switches; the adapter stops a case that does
not (for example a boost converter), and gates together with a sine source.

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
  With three independent simulators, one outlier cannot move the reference. GeckoCIRCUITS is compared with
  this median but is never part of it (`compare.NO_CONSENSUS`): its fixed step has no error control, and in a
  run with only one more tool half of its step error would be booked to Jouleon.

### 3. Equal solver settings

Every tool gets the same `rel_tol` (default 1e-6), `abs_tol` (1e-9) and maximum step `dt_max` of
the case, and reports on the same uniform grid (`grid_points`). Tool output is interpolated
linearly onto that grid. ngspice does not store t = 0 under `uic`; grid points before its first
time point are left out (not counted as error).

**Exception: GeckoCIRCUITS** has a fixed time step and no error control, so `rel_tol` and `abs_tol` do not
apply. The other tools treat `dt_max` as an upper limit and shorten the step where the tolerance asks for it; a
fixed step has to be short everywhere. Every case uses the same rule: the step is `dt_max/k` with the smallest
whole k ≥ 10 that puts every gate edge on the step grid (k = 10 in all present cases). The program does not
restart the trapezoidal rule after a jump, so its error at the start and at switching edges is of first order in
the step: with `dt_max` itself `rc-step` would be at 5.0e-3 (limit 1e-3) and `flyback` at 1.03e-2 (limit
1e-2), both above their limits, with `dt_max/10` they are at 5.0e-4 and 3.6e-3. The price is run time: at least ten steps per `dt_max`.

### 4. Metrics

- **Accuracy**: `max_k |y_k − ref_k| / max_k |ref_k|` per probe over the grid.
- **Run time** (median of `--repeat` runs), two times per tool, both in the report:
  - *total time* (`total_wall_s`): the whole command-line run as a user sees it;
  - *solver time* (`solve_s`): the numerical work alone, as the tool measures it itself.

  | Tool | Total time covers | Solver time covers |
  |---|---|---|
  | Jouleon | process start, read + parse the JSON input, solve, write the JSON result | `compute_time_s` the CLI measures with `--timing` around the tool call: input conversion, transient solve, building the result (sampled probes, statistics); SPICE-import cases also turn the schematic into nets. Since v3.16.1 without the tool descriptions, which the CLI builds once per process (about 4 ms); older reports contain them |
  | ngspice | process start, read the deck, transient analysis, `wrdata` output | "Transient analysis time" (`rusage trantime`): the time-step loop only, in steps of 1 ms |
  | OpenModelica | `omc` translation + C compilation (*build*, also shown separately) plus the run of the executable (start, initialisation, integration, CSV output) | "simulation" from `-lv=LOG_STATS`: the DASSL integration only |
  | Julia/MTK | process start, package load, system build, ODE problem, first solve incl. JIT, warm repeats, CSV output | warm `solve` in the running session (`@elapsed`, median of the repeats); first solve incl. JIT shown in brackets |
  | GeckoCIRCUITS | start of the Java machine and the program, opening the circuit file, netlist, first simulation, writing the signals | the time-step loop, measured by the driver: median of warm repeats in one process; first simulation incl. JIT shown in brackets |

  In both reports a ★ marks the fastest tool of each case. Only tools within the case tolerance count, and
  several are marked where the 1 ms steps of ngspice do not tell them apart (`fastest` in `xsim/report.py`).
  Compare solver times between tools for the kernels and total times for the user's view. The
  texts come from `TIME_SCOPE` in `xsim/report.py` (Markdown and HTML report).
- **Solver statistics**: accepted/rejected steps (Jouleon, Julia), time points and Newton
  iterations (ngspice), steps, f and Jacobian evaluations (OpenModelica), steps and step length
  (GeckoCIRCUITS).
- **Scaling**: `rc-ladder-N` with N = 10, 100, 1000 (21 to 2001 elements) and the same 1000 time
  steps shows how the linear solve scales with circuit size.

Fairness notes: OpenModelica and Julia pay a fixed compile cost (seconds to minutes) that pays
off for long runs and parameter sweeps; the report therefore shows build/JIT and solve separately.
GeckoCIRCUITS pays a fixed start-up of a few seconds (Java machine and user interface).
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

### 8. Time at equal accuracy

`run.py` gives every tool the same tolerance (rel_tol 1e-6), but the same tolerance does not mean the same
error: its times compare different accuracies. [`work_precision.py`](work_precision.py) runs each case with a
series of settings per tool, measures error and solver time of every run, and reports the fastest setting that
reaches a target error (the "work-precision" comparison of Hairer & Wanner, *Solving Ordinary Differential
Equations II*, §IV.10).

- The time of a tool is that of its fastest setting: out of 10 for the tools with error control, out of 6 for
  GeckoCIRCUITS. With the maximum step `dt_max` of the case, that step decides most of the time of ngspice.
- Tools with error control: `rel_tol` 1e-2 … 1e-6 (`abs_tol` = `rel_tol`/1000), each with the maximum step
  `dt_max` of the case and with 10 times that. GeckoCIRCUITS: fixed steps `dt_max` … `dt_max`/40.
- Error: against the closed form, or for a converter against the tool's **own** run at a much tighter
  setting (rel_tol 1e-8, `dt_max`/10; GeckoCIRCUITS `dt_max`/320). So the error says how far a run has converged, and the
  small differences between the circuit models do not count. The converged runs are compared with each other as a check.

Solver time in ms (2026-12-28, 4-core cloud container, median of 3 runs, Jouleon with the changes after 3.15.2,
ngspice 42 with a clock of 1 ms):

| case | tool | error ≤ 1e-2 | error ≤ 1e-3 | error ≤ 1e-4 |
|---|---|---|---|---|
| `flyback` | Jouleon | 56 | 56 | 96 |
| | ngspice | 76 | 147 | 221 |
| | GeckoCIRCUITS | 26 | 205 | not reached |
| `sync-buck` | Jouleon | 9 | 9 | 9 |
| | ngspice | 59 | 59 | 61 |
| | GeckoCIRCUITS | 15 | 45 | 279 |
| `diode-buck` | Jouleon | 10 | 10 | 10 |
| | ngspice | 56 | 56 | 56 |
| | GeckoCIRCUITS | 19 | 64 | 375 |
| `igbt-half-bridge` | Jouleon | 4 | 4 | 5 |
| | ngspice | 52 | 58 | 79 |
| | GeckoCIRCUITS | 4 | 14 | 91 |

The converged runs agree within 2.3e-5. The only case where Jouleon is not the fastest is the flyback at a coarse
target: with an allowed error of 1 % the fixed steps of GeckoCIRCUITS need half the time (its error there is
9e-3, that of Jouleon 5e-4). OpenModelica and Julia were not installed for this measurement.

Jouleon 3.16.2 needs less time per step. Solver time in ms of both versions, one after the other on one machine
(2026-12-29, 4-core cloud container, faster than that of the table above, median of 3 runs):

| case | version | error ≤ 1e-2 | error ≤ 1e-3 | error ≤ 1e-4 |
|---|---|---|---|---|
| `flyback` | 3.16.1 | 37 | 37 | 61 |
| | 3.16.2 | 18 | 18 | 27 |
| `sync-buck` | 3.16.1 | 9 | 9 | 9 |
| | 3.16.2 | 7 | 7 | 7 |
| `diode-buck` | 3.16.1 | 7 | 7 | 7 |
| | 3.16.2 | 5 | 5 | 5 |
| `igbt-half-bridge` | 3.16.1 | 4 | 4 | 4 |
| | 3.16.2 | 2 | 2 | 3 |

The flyback takes about half the time. In the first table GeckoCIRCUITS needs half the time of Jouleon at an allowed
error of 1 %, so the two are probably about equal there now; the other tools were not measured again.

**Which tolerance to use.** The converters above reach an error below 1e-3 with rel_tol 1e-3 to 1e-4 (the
default of the kernel is 1e-4). rel_tol 1e-6 costs the flyback more than twice the time of 1e-4 and
improves the error from 9e-5 to 2e-5.

### 9. Guard on the solver work

`crates/jouleon-cli/tests/solver_work.rs` runs with every `cargo test` and counts steps, factorisations, linear
solves and period integrations of benchmark and reference cases. The counts do not depend on the machine, so
it finds a change that makes the solver work more without measuring any time.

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

## Accuracy at tight tolerances (K6, #253)

**Question.** With `rel_tol` = 1e-6 the report showed a Jouleon error of about 1e-5 (`rc-step`) and
3e-5 (`rlc-ringdown`), OpenModelica (DASSL) 5e-8 and 1e-6. Is the error set by `dt_max` (trapezoidal
rule, order 2) or does the step control not honour `rel_tol`?

**Method** (state after K1/K2, `abs_tol` = 1e-9). `jouleon transient` on the two case netlists with
`rel_tol` = 1e-3 … 1e-8, once with the case's `dt_max` and once with a `dt_max` that never limits
the step (`rc-step` 1e-3 s = τ, `rlc-ringdown` 1e-5 s ≈ T/6). The error is
`max |y − y_ref| / max |y_ref|` (the metric of the report) against the closed forms of
`xsim/references.py`, measured twice: at the **step points** (output `waveforms` with
`max_points` = 100 000, which returns every accepted point) = integration error alone, and on the
case **grid** (501 / 601 points, `value_at`, linear interpolation) = integration + interpolation
error, as the report sees it. To check the step control itself, the **local** error of every
accepted step was computed from the closed form: one trapezoidal step started from the exact state,
compared with the exact state one step later (RC: (e^(−z) − (1 − z/2)/(1 + z/2))·(x(t_n) − x_∞),
z = h/τ; RLC: (e^(Ah) − (I − Ah/2)^(−1)(I + Ah/2))·x(t_n)), divided by the kernel's acceptance limit
`abs_tol + rel_tol·max|x|`. Worst probe shown (`v_c` and `i_r`/`i_l` differ by < 20 %).

`rc-step` (τ = 1 ms, t_stop = 5τ):

| rel_tol | steps (case dt_max 1e-5) | error at steps | error on grid | steps (dt_max = τ) | error at steps | error on grid | error / rel_tol | max local error / limit |
|---|---|---|---|---|---|---|---|---|
| 1e-3 | 500 | 3.1e-6 | 3.1e-6 | 20 | 8.0e-4 | 1.4e-3 | 0.8 | – |
| 1e-4 | 500 | 3.1e-6 | 3.1e-6 | 41 | 2.1e-4 | 3.9e-4 | 2.1 | 0.80 |
| 1e-5 | 500 | 3.1e-6 | 3.1e-6 | 86 | 4.9e-5 | 9.0e-5 | 4.9 | – |
| 1e-6 | 509 | 2.9e-6 | 5.5e-6 | 180 | 1.1e-5 | 1.9e-5 | 11 | 0.68 |
| 1e-7 | 574 | 1.9e-6 | 3.8e-6 | 384 | 2.4e-6 | 4.3e-6 | 24 | – |
| 1e-8 | 862 | 5.2e-7 | 9.0e-7 | 810 | 5.2e-7 | 9.1e-7 | 52 | 0.72 |

`rlc-ringdown` (ω₀ = 1e5 rad/s, α = 1e4 1/s, t_stop ≈ 4.8 periods):

| rel_tol | steps (case dt_max 1e-7) | error at steps | error on grid | steps (dt_max = 1e-5) | error at steps | error on grid | error / rel_tol | max local error / limit |
|---|---|---|---|---|---|---|---|---|
| 1e-3 | 3000 | 3.6e-5 | 3.6e-5 | 109 | 1.9e-2 | 1.9e-2 | 19 | – |
| 1e-4 | 3000 | 3.6e-5 | 3.6e-5 | 234 | 4.0e-3 | 4.0e-3 | 40 | 0.91 |
| 1e-5 | 3000 | 3.6e-5 | 3.6e-5 | 498 | 8.9e-4 | 8.9e-4 | 89 | – |
| 1e-6 | 3009 | 3.5e-5 | 3.5e-5 | 1044 | 2.1e-4 | 2.1e-4 | 206 | 0.95 |
| 1e-7 | 3063 | 3.4e-5 | 3.4e-5 | 2250 | 4.2e-5 | 4.2e-5 | 423 | – |
| 1e-8 | 4816 | 9.5e-6 | 9.5e-6 | 4712 | 1.0e-5 | 1.0e-5 | 1020 | 0.98 |

(Local error checked for the rows marked with a ratio; with the case `dt_max` the ratio is 0.08 /
0.65 / 0.72 (RC) and 0.08 / 0.78 / 0.90 (RLC) for rel_tol 1e-4 / 1e-6 / 1e-8.)

**Findings.**

1. **The step control honours `rel_tol` as a local (per-step) tolerance.** In every run the true
   local error of every accepted step is below the acceptance limit (worst 0.98 of it); the LTE
   estimate does not under-estimate. Nothing is broken in the control.
2. **With the case `dt_max` the error is the trapezoidal error of h = `dt_max`** for rel_tol ≥ 1e-6:
   the run takes exactly t_stop/`dt_max` steps and the error does not move with `rel_tol`. It matches
   the closed form of the trapezoidal global error: RC, x = e^(−t/τ) is integrated as
   R(z)^n = e^(−t/τ·(1 + z²/12 + …)), so the error is (t/τ)·z²/12·e^(−t/τ), largest at t = τ:
   e^(−1)·(10⁻²)²/12 = **3.07e-6** (measured 3.07e-6); RLC, phase error ω₀t·(ω₀h)²/12 under the
   envelope e^(−αt), largest at t = 1/α: (ω₀/α)·e^(−1)·(10⁻²)²/12 = **3.07e-5** (measured 3.07e-5).
   Only at rel_tol 1e-8 does the control shorten steps below `dt_max`.
3. **Where `dt_max` does not limit, the global error grows like rel_tol^(2/3)** (factor 4.4–4.6 per
   decade of rel_tol, both cases): a per-step limit LTE ∝ h³ ≤ tol gives h ∝ tol^(1/3) and a global
   error ∝ h² ∝ tol^(2/3), accumulated over all steps. The global error is therefore not bounded by
   `rel_tol`: about 10 × rel_tol for the RC (5 τ) and 200 × rel_tol for the RLC (phase error builds
   up over 30 rad) at rel_tol = 1e-6, and the ratio grows by 10^(1/3) per decade. This is the
   behaviour of SPICE-type error-per-step control with an order-2 method, not a defect; DASSL
   (variable order up to 5) reaches a global error close to its tolerance with far fewer steps.
4. **Linear interpolation onto the grid adds up to the same size again** when the grid does not fall
   on step points: `rc-step` rel_tol 1e-6 with the case `dt_max` 2.9e-6 at the steps but 5.5e-6 on the
   grid (the two rejected start steps shift the step points off the 1e-5 grid); with free steps the
   grid error is 1.8 × the step error. Bound h²/8·|x″|, i.e. (h/τ)²/8 = 1.25e-5 for the RC at
   h = 1e-5 s, the same order as the integration error (z²/12·e^(−1)). In `rlc-ringdown` the grid
   (0.5 µs) is a multiple of the 0.1 µs steps, so both coincide.
5. **The figures in #253** (1e-5 / 3e-5) were measured before K2; after K2 (exact ladder step
   lengths) the report values at rel_tol 1e-6 are 5.5e-6 (RC, of which 2.6e-6 interpolation) and
   3.5e-5 (RLC, all integration, set by `dt_max`).

**Consequence.** To reach OpenModelica's accuracy at rel_tol 1e-6 the trapezoidal rule would need
h ≈ 1.3e-6 s (RC, 3900 steps; e^(−1)·z²/12 = 5e-8) and h ≈ 1.8e-8 s (RLC, 17 000 steps; 3.66·(ω₀h)²/12 = 1e-6). Closing the gap needs a
higher-order method or a global-error-aware tolerance (follow-up issue, not in v2.4.0), and a
cubic Hermite interpolation of the output (it has x′ at every step point from the step equations)
to remove finding 4. Analytic case tolerances (1e-3) are met with a margin of ≥ 28 at the case
`dt_max` and need no change.

### Follow-up #262: SDIRK4 for error-controlled steps, cubic output

**Change** (`crates/jouleon-core/src/circuit/switching.rs`, module docs "Step control"). In a circuit
without switches, IGBTs and diodes whose sources are DC or sine, every step whose length the error
control sets (h < `dt_max`) is an SDIRK4 step (Hairer & Wanner II, Table IV.6.5: five stages sharing one LU factorisation of
step h/4, L-stable, stiffly accurate, order 4 with an embedded order-3 estimate, filtered by
(I − γhJ)⁻¹). Steps of length `dt_max` and every step of a switched circuit keep the trapezoidal
rule. Sampled output (`sample_times`, `sample_grid`) is a local cubic through up to four points
of the same event segment instead of linear interpolation (linear with a step, pulse or PWL
source). Runs with SDIRK4 steps integrate the loss powers with Gauss quadrature on the cubic.

**Measured** with [`accuracy.py`](accuracy.py) (`dt_max` = t_stop, so it never limits; error =
max |y − y_ref| / max |y_ref| over all probes, at the accepted steps and on the case grid):

| rel_tol | `rc-step` steps before → after | error on grid / rel_tol before → after | `rlc-ringdown` steps | error / rel_tol | `cauer-thermal` steps | error / rel_tol |
|---|---|---|---|---|---|---|
| 1e-3 | 20 → 8 | 1.5 → 0.93 | 108 → 47 | 18 → 1.8 | 40 → 20 | 1.5 → 1.2 |
| 1e-4 | 41 → 13 | 3.8 → 1.1 | 230 → 85 | 42 → 2.1 | 72 → 33 | 3.5 → 1.3 |
| 1e-5 | 86 → 25 | 9.0 → 1.1 | 497 → 152 | 89 → 2.1 | 140 → 54 | 8.8 → 1.5 |
| 1e-6 | 181 → 44 | 20 → 1.2 | 1061 → 266 | 196 → 2.0 | 283 → 92 | 23 → 1.1 |
| 1e-7 | 384 → 76 | 47 → 1.3 | 2220 → 468 | 453 → 2.1 | 592 → 160 | 56 → 1.3 |
| 1e-8 | 809 → 135 | 80 → 1.5 | 4755 → 824 | 934 → 2.3 | 1260 → 284 | 112 → 1.2 |

At the accepted steps alone the error is 0.02 … 0.5 × rel_tol; the rest is the cubic interpolation
(linear interpolation gave up to 10⁴ × rel_tol with the longer SDIRK4 steps; a degree-5 polynomial
overshot after the fast transient of `cauer-thermal`, 23 × rel_tol at 1e-3). The global error is
proportional to rel_tol (slope 0.99 in `tests/circuit_switching.rs`,
`halving_lte_tolerance_reduces_error`; before 0.63), and the error falls like N⁻⁴ with the number
of steps (slope −4.03, `error_controlled_steps_converge_with_order_four`).

With the case `dt_max` (the xsim runs) the steps are the trapezoidal steps of length `dt_max` as
before; only the output interpolation changes: rel_tol 1e-6, `rc-step` 5.5e-6 → 2.8e-6,
`cauer-thermal` 5.4e-6 → 2.4e-6, `rlc-ringdown` 3.5e-5 (unchanged, grid on the step points).

**Cost** (`accuracy.py`, rel_tol 1e-6, case `dt_max`, median wall time of the CLI against `main`
before the change on the same machine): `sync-buck`, `diode-buck`, `flyback`,
`igbt-half-bridge` take exactly the same steps and factorisations as before (20 421 / 20 421 /
122 070 / 4 033 steps; 29 / 30 / 2917 / 170 factorisations), wall time equal within the
measurement noise (±10 %). `rc-ladder-1000` (no switches): 1463 → 1059 steps, 17 → 12
factorisations, wall time +5 %. `transformer-4w` (no switches): 2407 → 2123 steps, 22 → 18
factorisations, wall time 7 → 11 ms (+50 %: SDIRK4 takes six solves per step), but the error against
a rel_tol 1e-11 run falls from 8.6e-5 to 4.2e-7 (from 86 to 0.4 × rel_tol); the old accuracy is
reached with rel_tol 1e-4 in 814 steps.

**Why not in switched circuits.** The loss evaluation integrates v·i of the recorded points
piecewise linearly; with the trapezoidal rule this matches the integration step by step (discrete
energy balance). With SDIRK4 steps in a converter, the dissipated power of two consecutive,
identical periods of the CLLC of `crates/jouleon-ai/tests/resonant_tools.rs` differed by up to
2e-5 relative (shooting's `loss_tol` is 1e-6), because a 3-ps shift of a located event moves the
step sequence and the quadrature with it. Converter steps are set by `dt_max` and the events in
most cases anyway (see the step counts above).

**Independent physics review** (verification role, before merge) found and the PR fixed:
- *Source jumps.* Step, pulse and PWL edges are not breakpoints. The first SDIRK4 stage is at h/4, so
  a jump in the first quarter of a step moved to the step start and the embedded estimate did not
  notice (RC step response 394 × rel_tol off; pulse-driven RC: P_R 3.2 % low). Such circuits keep
  the trapezoidal rule, whose estimate rejects the step (`tests/circuit_sdirk.rs`,
  `step_source_is_not_smoothed_over`, `pulse_driven_rc_reaches_its_closed_form_steady_state`).
- *Ringing.* A cubic through points on both sides of such a jump overshot a 1 mA current by 0.9 mA;
  the output stays linear with these sources.
- *Losses over long steps.* The piecewise-linear loss quadrature loses about (ωh)²/6 over the longer
  SDIRK4 steps (sine-driven RL at rel_tol 1e-4: P_R 1.4 % low). With Gauss quadrature on the cubic
  and the stored energies from the same cubic: P_R 3.9 × rel_tol, power-balance residual
  14.5 × rel_tol of the source power (it checks the derivative of the cubic, one order lower;
  `sine_driven_rl_losses_over_sdirk_steps`). The trapezoidal rule had 2.9e-3 low P_R there.
- *Core loss over long steps* (second review). The transformer iGSE took the flux piecewise linear
  on the accepted points; with SDIRK4 steps B̂ and P lose about (ωh)²/8. Each step is now sampled at
  `CORE_LOSS_SUBSAMPLES` = 32 sub-intervals of the cubic. Sine-driven transformer against
  P = k·f^α·B̂^β·V_e (`tests/circuit_transformer.rs`, `sine_driven_core_loss_matches_closed_form`),
  error of P in units of rel_tol at 1e-3 … 1e-8: 4.3, 3.5, 3.0, 7.9, 8.1, 22 (trapezoidal steps
  before #262: 17, 28, 159, 232, 644, 3696; without sub-sampling: 26 … 10 750). A flux that drifts
  over the window (start-up offset) was closed by a segment over the last sub-interval, which weighed
  the drift 32^(α−1) times more (P 4 % to 27 % high); runs with SDIRK4 steps now remove the drift as
  a linear ramp (`drifting_flux_core_loss_over_sdirk_steps`, within 4e-4 of the sine closed form).

**Not chosen:** variable-order BDF (DASSL): multistep, needs a restart at every event and orders
3–5 are not A-stable (they damp a lightly damped LC); Radau IIA: three coupled stages, a system
three times the size, no reuse of the companion stamps; error per unit step with the trapezoidal
rule: global error bound reached, but the steps grow like rel_tol^(−1/2) (about 30 × more at
1e-8) and the LTE-limited steps of `flyback` would multiply.

## Running it

```bash
# Once (Ubuntu 24.04, needs sudo + internet): ngspice, OpenModelica + MSL, Julia + MTK, GeckoCIRCUITS
benchmarks/xsim/setup-linux.sh
#   or, where build.openmodelica.org / julialang.org are blocked (e.g. the Claude cloud sandbox):
benchmarks/xsim/setup-linux.sh --conda /opt/xsim && source /opt/xsim/env.sh

cargo build --release -p jouleon-cli
python3 benchmarks/xsim/run.py                                   # all cases, every installed tool
python3 benchmarks/xsim/run.py --cases rc-step sync-buck --tools jouleon ngspice --repeat 5
python3 benchmarks/xsim/run.py --cases rc-ladder-10000 --heavy-timeout 600   # heavy case, opt-in
python3 benchmarks/xsim/accuracy.py                              # global error vs rel_tol (analytic cases), converter cost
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
`XSIM_JULIA_PROJECT` (Julia binary and project, default `benchmarks/xsim/julia`), `XSIM_GECKO_JAR`
(GeckoCIRCUITS with its dependencies, built by `setup-linux.sh` as `~/.xsim-gecko/gecko.jar`; without it
`geckocircuits` is left out; needs `java`, `javac` and `Xvfb`), `XSIM_JAVA_HOME` (its Java,
default: from the `PATH`).

CI: workflow **Cross-simulator benchmark** (`.github/workflows/xsim.yml`), Linux only, started by
hand (Run workflow, optional case list and repeat count) or by the PR label `ci:xsim`. It never
runs on push or on normal PR events, so it costs nothing unless started. The report lands in the
job summary and as artifact `xsim-results`. If `benchmarks/xsim/baselines/ubuntu-latest.json` exists it is
used as `--baseline` (performance gate, section 7). Julia is best effort: if it or the ModelingToolkit
packages do not install, `julia-mtk` is skipped or its cases are listed under *Errors*. GeckoCIRCUITS is best
effort too and is skipped with a warning if its download, its build or a short test run fails. Only Jouleon failures
(and performance regressions) fail the job. Start the workflow by hand once per release before the tag
([docs/releasing.md](../../docs/releasing.md)).

On every `v*` tag the release workflow (`release.yml`, job `xsim`) calls this workflow with
`soft-gate: true` (a failed gate becomes a warning, the report is kept) and its web job adds the
report to the web demo as the page `benchmark/` (`scripts/web/add_benchmark.py`: report.html with a
version bar, report.md, results.json), published on GitHub Pages at
`https://jouleon.github.io/jouleon/benchmark/` and linked from the demo's banner.

```bash
python3 benchmarks/xsim/work_precision.py                        # time at equal accuracy (section 8), about 4 min
```

## Known limits

- Translators cover R, C, L, V/I sources (dc, step, pulse, sine), PWM switches, diodes, IGBTs (with
  `phase`/`t_dead`) and transformers with 2 to 4 windings. Switches, diodes and IGBTs need `r_on > 0`
  (ngspice B source, Modelica); `pwl` sources stop with a clear message.
- **GeckoCIRCUITS** (measured 2026-12-26 with ngspice 42 and OpenModelica 1.27 as the other tools):
  - It meets the tolerance and the explicit checks in every case except probe `v_1` of `rc-ladder-10` and
    `rc-ladder-100` (2.1e-3 and 2.2e-3, limit 1e-3): the time constant of the first section is 10 steps of
    `dt_max`, and the first step after the voltage jump is only of first order.
  - `rc-ladder-1000` is left out: the adapter stops above 300 elements, the workflow skips the case. The program did not
    finish joining the 2001 components to a netlist within 100 s, before the first time step.
  - Gate edges need a step grid (`dt_max/k`, k ≤ 1000), and circuits with gates need zero initial values. Other
    cases stop with a clear message, as do diodes and IGBTs with r_off ≤ 10 kΩ (the program takes them for
    conducting).
  - A command of this adapter is killed after 120 s, so a hanging program cannot use up the time of a CI job.
  - Recorded values have single precision (relative rounding 6e-8).
- **Kernel input limit.** `transient_simulate` accepts up to `MAX_ELEMENTS` = 100 000 elements (raised from
  10 000 in v2.4.0, K3) and at most 10⁶ output values (time points × probes, K7). `rc-ladder-10000`
  (20 001 elements) runs with the sparse LU (K1) in about 2 s.
- The transformer reaches the kernel through the SPICE import (see above): timings of `flyback` and
  `transformer-4w` include nothing but the simulate command, but the netlist the kernel sees is the
  importer's reading of the K-coupled inductors (k = 1 form with explicit leakage).
- **Julia/ModelingToolkit 10 on GitHub (#264).** The first run with MTK 10.32.1 (2026-12-07, PR #263)
  stopped every `julia-mtk` case at `string(sol.retcode) == "Success" || error(...)`: the model build,
  simplification and `ODEProblem` passed, the solve did not. Cause: the OnePort's `v(t) = 0.0`,
  `i(t) = 0.0` (and the winding's `vm(t) = 0.0`) were meant as start guesses, but MTK 9/10 make a
  default of an unknown an equation of the initialization system; with a capacitor at v0 = 40 V
  (`vc ~ v`, `vc = 40`, `v = 0`) it is overdetermined. The components now give these values as
  `guess` metadata for MTK ≥ 9 ([`julia/oneport_guess.jl`](julia/oneport_guess.jl)) and keep the
  defaults for MTK 8 ([`julia/oneport_mtk8.jl`](julia/oneport_mtk8.jl)); the run log shows the first
  lines of a Julia `ERROR:` (the cause), not only the end of the stack trace. Result of the next
  GitHub run (run 47773121417, `ubuntu-latest`, 7.8 GB; error = max relative deviation from the
  reference; case tolerance 1e-3, 1e-2 for `transformer-4w` and the converters):

  | case (elements) | `julia-mtk` | error | wall time |
  |---|---|---|---|
  | `cauer-thermal` (10) | ok | 2.2e-12 | 43 s |
  | `rc-step` (3) | ok | 3.4e-15 | 33 s |
  | `rlc-ringdown` (3) | ok | 4.9e-14 | 37 s |
  | `rc-ladder-10` (21) | ok | 6.3e-10 | 57 s |
  | `rc-ladder-100` (201) | ok | 2.3e-9 | 319 s |
  | `transformer-4w` (8) | ok | 2.6e-5 | 48 s |
  | `rc-ladder-1000` (2001) | skipped (> 300 elements) | – | – |
  | `sync-buck` (6), `diode-buck` (6), `flyback` (9), `igbt-half-bridge` (14) | `solve failed: Unstable` | – | – |

  (Wall time includes package load and JIT compilation, about 30 s; the job took 28.5 min, of which
  11.5 min install and precompile, under the 30-min budget.)
  *Why the four converters fail, and why they stay listed here:* the translator models switches,
  diodes and IGBTs as `ifelse` characteristics (r_on 0.01 to 0.03 Ω against r_off 10⁶ Ω) driven by
  the registered gate function, without event detection. `Unstable` is the return code of the
  solver's default `unstable_check`: the state became non-finite (not a step-size limit). Most likely
  cause: at each edge the conductance jumps by eight orders of magnitude inside a Rosenbrock step,
  whose linearisation (Jacobian from the other side of the edge) then diverges; the log shows only the
  return code. Ngspice and OpenModelica handle the same edges with
  breakpoints and events, and Jouleon with its event location, so these cases still have two
  independent tools. A working MTK translation needs the switch state as a discrete variable changed
  by callbacks at the PWM edges and diode zero crossings (MTK `discrete_events` /
  `continuous_events`), i.e. a new set of switched components: follow-up issue (see the PR of #264).
  *Memory and the element limit:* `rc-ladder-100` (201 elements) raised the runner from 1.9 GB to
  5.8 GB of 7.8 GB during the MTK model build and code generation (memory line per minute in the job
  log), so about 4 GB for 201 elements; `rc-ladder-1000` (2001 elements) exhausted the runner in the
  first run. The workflow therefore keeps `--tool-max-elements julia-mtk=300`.
- Julia 1.9 (the newest Julia on conda-forge, used in the Claude cloud sandbox) resolves only
  ModelingToolkit 8.76. With it the `sync-buck` DAE (switch current as algebraic unknown) stalls at
  t = 6 µs (Rodas5P, Rodas4, FBDF all hit maxiters), and `rc-ladder-1000` does not finish the
  model build within 30 min. The GitHub workflow installs the current Julia/MTK 10; check there
  before drawing conclusions about MTK.

## Next steps (not in this version)

1. Templates of `periodic_steady_state` (mode 3) against ngspice long runs.
2. **Electro-thermal coupling** (losses ↔ T_j) against a Modelica model with a `HeatPort`.
3. **Larger scaling** beyond N = 10 000 (thermal networks with many nodes, parasitics); the
   baseline gate (section 7) catches performance regressions.
4. **2D field solver** (`jouleon-fem2d`) against command-line FEM codes (Elmer, GetDP + Gmsh) in
   a separate family.
