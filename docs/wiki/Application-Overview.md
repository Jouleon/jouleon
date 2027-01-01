# Application overview

Jouleon is an electro-thermal simulation tool for power electronics. Its focus is the
**power loss** of semiconductors and passive components and the **temperatures** that follow
from it. A 2D finite-element field solver adds the effects that a lumped network cannot show:
skin and proximity effect, eddy currents, AC resistance, inductance and parasitic capacitance.

Design goals:

- **Local first.** Simulations, models and project data stay on the device. No account and no
  network connection are needed to calculate.
- **Desktop first.** Windows and Linux are the main targets, Android follows with the same
  pages in a phone layout. macOS and iOS come last (milestone v4.0.0, on hold).
- **One core, many access paths.** The app, the AI assistant, the MCP server, the command line
  and the Python package all call the same Rust core.
- **Verified physics.** Every model change comes with a reference case against an independent
  expected value (closed form, literature value or a reference solver).

## What you can calculate

### Converter templates

Each template has a form, a stored schematic and closed-form loss equations (mode 1) plus the
circuit simulation modes 2 and 3:

| Template | Notes |
|----------|-------|
| Synchronous buck | Reference topology, also used by the magnetics designer, load profiles and optimizer |
| Half bridge DC-DC | Phase leg with fixed duty, bidirectional |
| Boost | |
| Dual active bridge (DAB) | Simulates between two fixed DC voltages |
| Isolated phase-shifted full bridge | |
| Flyback | |
| Push-pull | |
| CLLC and bidirectional CLL | Resonant; mode 1 solves the exact steady state with R_DS(on) |
| B6 inverter | Sine PWM, f_sw is an integer multiple of f_out |
| Own circuit | A project built from the schematic editor or imported from a SPICE netlist |

### Simulation modes

| Mode | What it does | Speed |
|------|--------------|-------|
| 1 – Analytical | Closed-form loss equations from datasheet curves | instant |
| 2 – Switching cycle | Time-domain simulation with ideal switches, period by period, until the circuit has settled | seconds |
| 3 – Steady state | Periodic steady state directly with a shooting method, including thermal coupling | seconds |
| 4 – Load profile | Thermal long-term simulation over seconds to hours (e.g. drive cycles) with rainflow counting of ΔT_j | seconds to minutes |

### Loss and thermal models

| Part | Model |
|------|-------|
| MOSFET / SiC / GaN | R_DS(on)(T_j, I); E_on/E_off(I, U, T_j) maps from the datasheet; Q_rr / E_rec of the body diode |
| MOSFET, one switching edge | Channel current from V_GS and V_DS, voltage-dependent capacitances, body diode with reverse recovery, gate resistance, package inductances; from datasheet values |
| Conducted emission (EMC) | Disturbance voltage at an artificial network from 150 kHz to 30 MHz with common and differential mode; since 3.14 also sine PWM, PFC and mains rectifiers with a calculated receiver (peak, quasi-peak, average); ideal switches or whole periods with the MOSFET model of the switching edge; drawn parasitics |
| Radiated emission (estimate) | Since 3.15: allowed current of cables and loops, and field strength from a measured current or, since 3.15.1, from one calculated from the schematic, from 30 MHz to 300 MHz at 1 m, 3 m and 10 m, next to limits of UN R10, CISPR 11 and the FCC; enclosure, shields and other cables are not included |
| IGBT + diode | V_CE0 + r_CE·I (temperature dependent); E_on/E_off/E_rec maps |
| Inductors and transformers | Core loss with Steinmetz / iGSE; winding loss with skin and proximity effect (Dowell) or an F_R(f) table from the 2D field solver |
| Capacitors | ESR(f, T), ripple current |
| Thyristor | Since 3.17: on-state line V_T0 + r_T·I, firing angle relative to the line voltage, check of the turn-off time t_q |
| Frequency response | Since 3.17: Bode plot, input and output impedance and loop gain of a drawn circuit with its real switching, no averaged model |
| Saturating inductors, voltage-dependent capacitors | Since 3.16: flux over the current or charge over the voltage from data sheet values, a table or a core with air gap, in the time domain and the steady state |
| Thermal path | Foster and Cauer networks from Z_th curves (with Foster→Cauer conversion), heat sinks, thermal interface material, shared heat sink; since 3.16 drawn in the schematic, and T_j(t) of own circuits with the ripple |

Losses depend on the junction temperature and the temperature depends on the losses. Jouleon
couples both networks in a fixed-point iteration (modes 1–3) or exchanges values per time step
or period (mode 4). Warnings flag operating points beyond T_j,max, core saturation (B_sat) and
the validity range of the magnetics models.

### 2D field simulation

The field solver (`jouleon-fem2d`) works on planar and axisymmetric cross-sections:

| # | Formulation | Results |
|---|-------------|---------|
| F1 | Stationary current flow | DC current distribution, R_DC of busbars and connectors |
| F2 | Magnetostatics | Inductance, mutual inductance, air gap, saturation (non-linear B-H) |
| F3 | Time-harmonic eddy currents | Skin and proximity effect, R_ac(f), L(f), eddy-current losses |
| F4 | Electrostatics | Capacitance matrix between conductors, PCB traces and windings; field strength |
| F5 | Transient magnetodynamics | Non-sinusoidal currents, saturation with eddy currents, field–circuit coupling |
| F6 | 2D heat conduction | Temperature field from the loss density, σ(T) coupling |

Geometry comes from parametric templates (round wire, tube, two-wire line, foil winding,
busbar, coaxial line, microstrip, toroid, …), from the built-in geometry editor, or from Gmsh
`.msh` and DXF files. The mesher is written in Rust; Gmsh is only an optional external program.
Results (R_ac, L, C) can be transferred into the loss and thermal models of the project.

## The app

The Flutter app is available in **English and German**. A **conversation** is the main input: it
takes typed commands (`f_sw 400k`, `/new buck`, `/show plot`), shows every calculation as a card
and, with the assistant switched on, answers questions and carries out requests. Every page is a
**tab** next to it that opens by itself when it has something new; on a phone conversation and
tabs take turns. The pages:

| Page | Purpose |
|------|---------|
| Project | Choose a template or own circuit, enter the operating point, parts and cooling, run modes 1–3, see the loss balance, temperatures, warnings and waveforms; parameter sweep; PDF report |
| Plot | Curves from the project, schematic editor and field transients; computed signals from expressions such as `V(out) - V(out_n)`; cursors A/B with Δ, mean, RMS, min, max; notes; CSV and PNG export; since 3.14 harmonics with THD, and power and power factor next to limits for mains currents |
| Schematic | Draw a circuit (R, L, C, sources, MOSFET, diode, transformer, probes), attach library parts, simulate it with the transient solver, turn it into a project; touch layout on phones |
| Switching edge | Since 3.9: a short window around one edge of a run again with real MOSFETs (V_DS, I_D, V_GS, overshoot, heat), and a double-pulse test with E_on, E_off and E_rec |
| EMC | Since 3.12: disturbance voltage of the drawn circuit against limits and a measured curve, common and differential mode, smallest margins, and a list of what the calculation lacks |
| Field 2D | Field templates and geometry editor, F1–F6 solutions as colour maps with field lines, R_ac/L/C extraction; since 3.14 stray field over the distance and induced voltage |
| Magnetics | Inductor designer: core, material, air gap, round wire / foil / litz; L, B̂, saturation margin, core and winding loss, ΔT; design proposals |
| Load profile | Mode 4: T_j(t) and P(t) over a load profile, rainflow table of temperature cycles |
| Optimizer | Vary 1–4 parameters within bounds; grid evaluation (heat map) or search (Brent / golden section / Nelder–Mead); minimise loss or T_j, maximise efficiency. Since 2.13: surrogate-assisted search (RBF or MLP) over up to 6 parameters, with the kernel-checked points and the surrogate's estimate ± σ next to each kernel value |
| Buck (demo) | Quick buck loss calculator |
| Report | Tables of the PDF report, export |
| Datasheet | Values read from a datasheet PDF or a PLECS loss model of a MOSFET, to confirm and save into the own part library |
| Settings | Language, own part library, saved conversations, assistant backend and models, MCP server with access token, Git workspace |
| Versions | Also opened from the sync status in the sidebar; since 3.0, desktop and Android: projects and your own part library in a Git repository, synced between devices; local changes, branches, history, released versions with compare, team library ([Git support](Git-Support)) |

Projects are saved as `.jouleon` files (JSON); with a Git workspace they are also synced and
versioned ([Git support](Git-Support)). On Android, long calculations keep running in the
background.

### Web demo

A browser version runs the same Rust core as threaded WebAssembly: conversation with
commands, project, results, schematic editor, plot, switching edge, EMC, parameter sweep, open/save via upload/download
and the PDF report. Everything is calculated in the browser and your data is sent nowhere. The
assistant works with a small language model that runs in the browser: when the visitor asks for
it, the browser downloads the model (1.4 GB) from Hugging Face and its program for the graphics
card from GitHub, and keeps the model for the next visit. It needs a browser with WebGPU. Field page,
magnetics designer, load profiles, optimizer, cloud assistant and other local models are in the
desktop and Android app only, the MCP server in the desktop app.

[Open the web demo](https://jouleon.github.io/jouleon/) (latest release, GitHub Pages).

## AI features

- **The AI never calculates.** The assistant only chooses tools and their inputs; every number
  comes from Jouleon's own tools (`jouleon-ai::tools`, one definition per tool). Numbers that
  cannot be traced to a tool result are highlighted.
- **Local by default.** On the desktop a GGUF model runs through llama.cpp on the CPU
  (recommended: Qwen2.5 1.5B / 7B Instruct, Phi-3 mini). On Android the local assistant uses
  Gemini Nano of the operating system. A cloud backend (Anthropic API with your own key) is
  opt-in only.
- The assistant is **off by default**; Jouleon works fully without it. It can propose changes
  to the project, but the user confirms every change.

## MCP server and other interfaces

| Interface | Use |
|-----------|-----|
| [MCP server](MCP-Server) | Lets AI clients such as Claude create and simulate circuits, calculate losses and read the open project (`jouleon://project/current`). Runs on your computer, read-only access to projects. As a package for Claude Desktop, with the program `jouleon mcp` (stdio or HTTP) or from the app settings (127.0.0.1, bearer token). [Step-by-step guide](MCP-Server) |
| Command line (`jouleon`) | Batch runs and CI tests, e.g. `jouleon buck --v-in 48 --v-out 12 --i-out 20 --i-ripple 4 --f-sw 200e3 --t-ambient 40` |
| Python package (`jouleon`) | PyO3 bindings for scripts and notebooks (Python 3.15) |

Tools available through all paths include converter losses for every template
(`buck_losses`, `boost_losses`, `dab_losses`, `flyback_losses`, …), thermal tools
(`thermal_impedance`, `thermal_step_response`, `foster_to_cauer`, `shared_heatsink_temperatures`), losses and junction temperatures of own circuits, also over time, and thermal networks on their own
(`circuit_losses`), Bode plots, impedances and loop gain of own circuits (`circuit_frequency_response`), inductors that saturate and voltage-dependent capacitors (`nonlinear_characteristic`),
circuit simulation (`transient_simulate`, `periodic_steady_state`, `schematic_simulate`), new
schematics (`schematic_create`), real
switching edges (`switching_edge`, `double_pulse_test`; not for a local model in the app),
conducted emission against limits, its filter and the choice between disturbance and switching losses
(`conducted_emission`, `emc_filter_design`, `emc_filter_response`, `emc_trade_off`, not for a local model
either), an estimate of the radiated emission (`radiated_emission`),
harmonics, THD and power factor of a run next to the limits for mains currents (`signal_analysis`), the stray field of
conductors and coils (`field2d_stray_field`), magnetics (`magnetics_design`, `magnetics_losses`), load profiles and lifetime
(`load_profile_simulate`, `simulate_mission`, `rainflow`), optimisation (`optimize_design`,
since 2.13.0 optionally surrogate-assisted, see [surrogate.md](https://github.com/jouleon/jouleon/blob/main/docs/surrogate.md)) and
project/library access (`validate_project`, `evaluate_project`, `list_components`,
`get_component`, `propose_component`, `import_plecs_model`).

## Architecture

```
┌──────────────────────────────────────────────────────────────────┐
│ Flutter app (Dart): project, plot, schematic, field, magnetics,  │
│ load profile, optimizer, library, assistant, settings            │
└───────────────▲──────────────────────────────────────────────────┘
                │ flutter_rust_bridge (typed Dart API, async/streams)
┌───────────────┴──────────────────────────────────────────────────┐
│ jouleon-ffi: thin bridge layer (types and calls, no physics)     │
├──────────────┬───────────────┬───────────────┬───────────────────┤
│ jouleon-core │ jouleon-      │ jouleon-ai /  │ jouleon-mcp       │
│ MNA solver,  │ library,      │ jouleon-llm   │ MCP server        │
│ loss and     │ jouleon-io    │ tools, agent  │ (stdio + HTTP)    │
│ thermal      │ parts, files  │ loop, models  │                   │
├──────────────┴───────────────┴───────────────┴───────────────────┤
│ jouleon-fem2d: 2D FEM field solver (F1–F6)                       │
└──────────────────────────────────────────────────────────────────┘
      ▲ PyO3                   ▲ same tool definitions
 jouleon-py (Python)     jouleon-cli, external AI agents
```

Each building block is its own public repository in the GitHub organisation
[jouleon](https://github.com/jouleon) with its own version; the umbrella repository
[jouleon](https://github.com/jouleon/jouleon) pins them to Git tags, and every release lists the
tags it is built from (compatibility table in the release notes).

| Repository | Crate | Content |
|------------|-------|---------|
| [jouleon-core](https://github.com/jouleon/jouleon-core) | `jouleon-core` | Data model, MNA network solver (sparse LU, implicit integration with step control, Newton–Raphson), loss and thermal models, converter topologies. No I/O; compiles for Android and WebAssembly |
| [jouleon-fem2d](https://github.com/jouleon/jouleon-fem2d) | `jouleon-fem2d` | 2D finite elements: geometry, Rust mesher, formulations F1–F6, post-processing |
| [jouleon-library](https://github.com/jouleon/jouleon-library) | `jouleon-library` | Component library, datasheet values, Foster/Cauer models, characteristic curves |
| [jouleon-io](https://github.com/jouleon/jouleon-io) | `jouleon-io`, `jouleon-surrogate`, `jouleon-sketch` | `.jouleon` project format, CSV export, SPICE netlist import (subset), Gmsh/DXF import; surrogate models for sweeps and the optimiser; schematic from the photo of a drawn circuit |
| [jouleon-vcs](https://github.com/jouleon/jouleon-vcs) | `jouleon-vcs` | Git workspaces: sync of projects and your own part library through any Git host, merge by meaning, released versions (tags), branches ([Git support](Git-Support)) |
| [jouleon-ai](https://github.com/jouleon/jouleon-ai) | `jouleon-ai`, `jouleon-llm` | Tool definitions (the single source for assistant, MCP, CLI and Python) and agent loop; model backends: local llama.cpp, Gemini Nano on Android, optional cloud |
| [jouleon-mcp](https://github.com/jouleon/jouleon-mcp) | `jouleon-mcp` | MCP server based on `rmcp` |
| [jouleon-python](https://github.com/jouleon/jouleon-python) | `jouleon-py` | Python bindings (PyO3 / maturin) |
| [jouleon-app](https://github.com/jouleon/jouleon-app) | `jouleon-ffi`, `app/` | Flutter application (desktop, Android, web) and its `flutter_rust_bridge` bridge |
| [jouleon-encyclopedia](https://github.com/jouleon/jouleon-encyclopedia) | – | Articles in English and German about how Jouleon calculates; the apps ship a copy |
| [jouleon](https://github.com/jouleon/jouleon) | `jouleon-cli` | `jouleon` command line program, reference cases, benchmarks, release pipeline |

**Ground rules.** Physics lives only in `jouleon-core` and `jouleon-fem2d`; all other crates and
the app translate and present. SI units everywhere (temperatures in °C at the API). Only
permissively licensed dependencies are linked into the product.

## Validation

- Reference cases with analytical solutions (RC networks, buck, Z_th step response, skin depth,
  Dowell, coaxial capacitance, …) run in CI.
- Python (NumPy/SciPy) oracles for single models.
- A cross-simulator benchmark compares the transient kernel with ngspice, OpenModelica,
  Julia/ModelingToolkit and GeckoCIRCUITS (`benchmarks/xsim`). Every release runs it and publishes the report
  with the web demo: [benchmark report](https://jouleon.github.io/jouleon/benchmark/).
- Every pull request that changes physics needs a review by a verification role before merge.

## Platforms and distribution

| Platform | Status |
|----------|--------|
| Windows 10/11 (x86-64) | MSI installer and portable ZIP; unsigned for now (signing and Microsoft Store is a separate milestone, on hold) |
| Linux (x86-64) | AppImage and tar.gz |
| Android 9+ | APK and AAB; Play Store closed test pending |
| Web | [Demo on GitHub Pages](https://jouleon.github.io/jouleon/) (with the [benchmark report](https://jouleon.github.io/jouleon/benchmark/) of the release) and as `jouleon-<version>-web.zip` |
| Python | Wheels from the release workflow |
| macOS, iOS | After the desktop application is finished (v4.0.0, on hold) |

See the [Milestone plan](Milestone-Plan) for dates and status.
