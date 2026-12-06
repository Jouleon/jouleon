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
| `switch` with PWM `gate` | `S` + `SW` model (ron, roff, vt = 0.5) + `PULSE` gate | `Ideal.IdealClosingSwitch` + `BooleanPulse` | `PwmSwitch` (registered `gate_r(t)`), `tstops` at every edge |
| `initial_state: element_ic` | `.tran … uic` | fixed start values | `u0` |
| current probe | 0 V sense source in series | element `i` | element `i` |

Translating from one file rules out "different circuit" errors and makes new cases cheap: write
one JSON file, every tool gets it. Families (e.g. `rc-ladder`) generate circuits of growing size.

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
`source`; they are evaluated for every tool. The full curves (expected and every tool) are in
`<case>.csv`.

### 6. Gate

`run.py` exits with 1 if the Jouleon kernel errors, misses a case tolerance (analytic cases
1e-3, buck consensus 1e-2) or fails an explicit `check`. Failures of the other tools are reported but do not fail the run.

## Cases

| Case | What it checks | Reference | Tolerance |
|---|---|---|---|
| `rc-step` | first-order step, current and voltage | closed form | 1e-3 |
| `rlc-ringdown` | under-damped oscillation (phase and amplitude error of the integrator) | closed form | 1e-3 |
| `cauer-thermal` | stiff 4-stage thermal Cauer ladder (τ = 0.5 ms … 5 s) as electrical analogue | exact eigen solution | 1e-3 |
| `sync-buck` | synchronous buck start-up, 800 switching events, ideal-ish switches | consensus | 1e-2 |
| `rc-ladder-{10,100,1000}` | scaling of run time with circuit size | consensus | 1e-3 |

## Running it

```bash
# Once (Ubuntu 24.04, needs sudo + internet): ngspice, OpenModelica + MSL, Julia + MTK
benchmarks/xsim/setup-linux.sh
#   or, where build.openmodelica.org / julialang.org are blocked (e.g. the Claude cloud sandbox):
benchmarks/xsim/setup-linux.sh --conda /opt/xsim && source /opt/xsim/env.sh

cargo build --release -p jouleon-cli
python3 benchmarks/xsim/run.py                                   # all cases, every installed tool
python3 benchmarks/xsim/run.py --cases rc-step sync-buck --tools jouleon ngspice --repeat 5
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
job summary and as artifact `xsim-results`.

## Known limits

- Translators cover R, C, L, V/I sources (dc, step, pulse, sine) and PWM switches without phase
  or dead time and with `r_on > 0`. Diodes, IGBTs, transformers and `pwl` sources stop with a clear
  message.
- Julia 1.9 (the newest Julia on conda-forge, used in the Claude cloud sandbox) resolves only
  ModelingToolkit 8.76. With it the `sync-buck` DAE (switch current as algebraic unknown) stalls at
  t = 6 µs (Rodas5P, Rodas4, FBDF all hit maxiters), and `rc-ladder-1000` does not finish the
  model build within 30 min. The GitHub workflow installs the current Julia/MTK 10; check there
  before drawing conclusions about MTK.

## Next steps (not in this version)

1. **Diode and IGBT** (`v_f0`, `v_ce0`, piecewise linear): ngspice B-source or `D` with a PWL
   model, Modelica `Ideal.IdealDiode`, MTK piecewise expression; then the diode buck and the
   templates of `periodic_steady_state` (mode 3) against ngspice `.pss`-free long runs.
2. **Transformer / coupled inductors** (`K` in ngspice, `Basic.Transformer`, MTK mutual
   inductance).
3. **Electro-thermal coupling** (losses ↔ T_j) against a Modelica model with a `HeatPort`.
4. **Larger scaling** (N = 10 000) once the kernel has a sparse LU; track the run time per release
   in `results.json` to catch performance regressions.
5. **2D field solver** (`jouleon-fem2d`) against command-line FEM codes (Elmer, GetDP + Gmsh) in
   a separate family.
