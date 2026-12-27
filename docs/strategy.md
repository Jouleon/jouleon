# Jouleon – Implementation strategy

As of 2026-11-27 · Status: draft for discussion (revised: desktop priority, Flutter experience, 2D field simulation)

This document describes how Jouleon can be implemented technically: programming language,
architecture, computation core, AI features, MCP interface and a phased roadmap.

## 1. Requirements

| # | Requirement | Consequence for the technology |
|---|-------------|--------------------------------|
| A1 | Runs on Windows, Linux, macOS, Android and iOS | One shared core that compiles for all five platforms; UI framework with mobile support. Order: Windows/Linux first, then Android; macOS and iOS only after the finished desktop app (decision 2026-11-30) |
| A2 | As much as possible local / offline | Solver, part library, project data and AI model run on the device; cloud only optional |
| A3 | Calculation of power loss, electrically and thermally coupled | Own numerical core (network solver, loss models, thermal networks) |
| A4 | AI features | Local LLM (on-device) plus optional cloud model; the assistant uses the same tools as MCP |
| A5 | MCP interface | Jouleon is an MCP server (start simulations, read results); optionally also an MCP client |
| A6 | Maintainable by a small team | As few languages as possible, one codebase for all platforms |
| A7 | **Desktop has priority**, mobile follows | Optimize desktop operation first (mouse, large plots, several windows); mobile may come later |
| A8 | Existing experience with Flutter/Dart | Save the learning time for the UI framework |
| A9 | **Electrodynamic simulation in 2D** (skin and proximity effect, eddy currents, magnetics) | Own FEM module in the Rust core, coupled to the network and thermal model (section 6) |

## 2. Recommendation in brief

> **Computation core in Rust, user interface with Flutter (Dart), connected through
> `flutter_rust_bridge`, local AI through llama.cpp, MCP server with the official
> Rust SDK (`rmcp`).** Tauri 2 is an equivalent alternative (section 3.2).

Reasoning: Rust compiles natively for all five platforms without a runtime (and
additionally to WebAssembly). It is as fast as C++ but memory-safe. Flutter is stable on
Windows, Linux, macOS, Android and iOS, and with existing Flutter experience the
user interface is built fastest. Because all physics lives in the Rust core, the
UI decision stays replaceable.

## 3. Comparison of options

### 3.1 Language for the computation core

| Option | Strengths | Weaknesses | Rating |
|--------|-----------|------------|--------|
| **Rust** | Native performance, memory-safe, one build system (Cargo) for all targets incl. Android/iOS/WASM, good numerics crates (`faer`, `nalgebra`), Python bindings through PyO3 | Steeper learning curve, fewer ready-made simulation libraries than C++ | **Recommended** |
| C++ (20/23) | Largest ecosystem for numerics (Eigen, SUNDIALS, KLU), language well known in the industry | Memory errors, cross-compiling for mobile is tedious (CMake, NDK, Xcode), slower development | Good alternative if the team already masters C++ |
| Python (NumPy/SciPy) | Very fast for prototypes, ideal for validation | Hardly usable productively on Android/iOS, slow for custom loops, hard to distribute | Only for prototypes, validation and scripting through bindings |
| Kotlin Multiplatform | Good mobile integration, one language for core + UI | Weak numerics ecosystem, weaker native performance on iOS/desktop, hardly any WASM | Not recommended for the core |
| Julia | Excellent for differential equations (DifferentialEquations.jl) | No mobile support, large runtime | Not suitable for A1 |

### 3.2 Framework for the user interface

| Option | Strengths | Weaknesses | Rating |
|--------|-----------|------------|--------|
| **Flutter (Dart) + `flutter_rust_bridge`** | Stable on all 5 platforms, very mature on Android/iOS, uniform rendering (looks the same everywhere), good performance even with large plots (own rendering with Impeller/Skia), **existing experience** | Second language (Dart) next to Rust; fewer ready-made libraries for technical plots and schematic editors, these are partly drawn by hand (`CustomPainter`); larger app packages | **Recommended** |
| **Tauri 2 + TypeScript/Svelte** | Rust core integrated directly (no bridge), small packages (system WebView), huge choice of web libraries for plots and schematic editors, same UI also as a web demo | Third language (TypeScript), mobile support only since Tauri 2.0 (Oct 2024) and less mature, WebView differences between platforms (WebView2, WebKitGTK, WKWebView) | **Equivalent alternative** |
| Qt 6 (C++/QML) | Very mature for technical desktop software, good charts | License questions (LGPL/commercial), mobile builds are laborious, forces C++ | Only sensible with a C++ core |
| Compose Multiplatform | Native mobile UI, Kotlin | iOS/desktop still less mature, bridge to Rust needed | Not recommended |
| egui / Slint (pure Rust) | One language, very fast | Fewer components, limited mobile, operation feels less "native" | Possibly for internal tools |

#### Flutter and Tauri compared directly

| Criterion | Flutter + Rust | Tauri 2 + Rust |
|-----------|----------------|----------------|
| Desktop (Windows/Linux/macOS) | stable | stable, very mature |
| Android / iOS | very mature, large choice of plugins | works since 2.0, smaller plugin offering, more manual work for native functions |
| Connection of the Rust core | through `flutter_rust_bridge` (generated code, async, streams) – proven, but one more layer | directly through Tauri commands, same process |
| Languages in the project | Rust + Dart | Rust + TypeScript |
| Plots / schematic editor | Libraries exist (e.g. `fl_chart`, `graphic`), for measurement-data plots with many points and for the editor, custom widgets are more likely | very large choice (uPlot, ECharts, Plotly; editor building blocks such as JointJS/React Flow) |
| Package size | approx. 20–40 MB | approx. 5–15 MB |
| Web demo | Flutter Web possible, core as WASM | natural, core as WASM |
| Existing experience | **yes** | no |

**Answer to the question "does Tauri work with a mobile application?":** Yes. Since Tauri 2.0,
Android and iOS are officially supported; the desktop part is more mature than the mobile part.
For a desktop-first strategy, Tauri would therefore be sufficient. The existing experience
tips the decision towards Flutter: it saves learning time and lowers the risk on mobile.

**Decision point:** In phase 0, build a small prototype (Rust core + plot with
100,000 points + parameter form), with Flutter as the main path. The core is independent
of the UI, so a later switch affects only the user interface.

## 4. Architecture

```
┌────────────────────────────────────────────────────────────────────┐
│  User interface (Flutter/Dart; alternative: Tauri 2 + TypeScript)   │
│  Schematic editor · 2D geometry · Plots · Field maps · AI chat      │
└───────────────▲────────────────────────────────────────────────────┘
                │ flutter_rust_bridge (generated, typed Dart API; async/streams)
┌───────────────┴────────────────────────────────────────────────────┐
│  jouleon-ffi (Rust bridge in jouleon-app): data types and calls     │
├──────────────┬──────────────────┬─────────────────┬────────────────┤
│ jouleon-core │ jouleon-library  │ jouleon-ai      │ jouleon-mcp    │
│ Solver,      │ Part DB          │ local LLM,      │ MCP server     │
│ loss and     │ (SQLite),        │ agent loop,     │ (stdio + HTTP) │
│ thermal models│ datasheet import│ cloud optional  │                │
├──────────────┴──────────────────┴─────────────────┴────────────────┤
│ jouleon-fem2d: 2D field simulation (FEM) – skin/proximity effect,  │
│ eddy currents, magnetics, current distribution → R_ac(f), L, loss  │
│ density                                                            │
└────────────────────────────────────────────────────────────────────┘
         ▲                                     ▲
         │ PyO3                                │ same tool definitions
   jouleon-py (Python package)          external agents (Claude, IDEs, …)
```

Basic rule: **The core knows no UI.** Everything the UI can do is also reachable through the
Rust API, through Python and through MCP. The Flutter app contains no physics,
only display and operation. This makes the AI assistant, MCP and
automation not extra features, but other ways into the same core.

### 4.1 Repositories and crates

Since milestone v3.0.0 (multi-repo split R0–R6, #319–#325) every building block is a repository
of its own in the GitHub organisation [jouleon](https://github.com/jouleon), with its own SemVer
version, CI (shared workflows of `jouleon-ci`) and tags; the umbrella repository `jouleon` pins
them to Git tags and builds the product from exactly those pins. Plan and reasons:
[roadmap/multi-repo-strategy.md](roadmap/multi-repo-strategy.md).

| Repository | Crate | Content |
|------------|-------|---------|
| `jouleon-core` | `jouleon-core` | Data model (netlist, parts, thermal network), solver, loss models; no I/O, close to `no_std`, also compiles to WASM |
| `jouleon-fem2d` | `jouleon-fem2d` | 2D field simulation with finite elements: geometry, meshing, formulations, post-processing (section 6) |
| `jouleon-library` | `jouleon-library` | Part library, import of datasheet values, Foster/Cauer models, characteristic curves |
| `jouleon-io` | `jouleon-io`, `jouleon-surrogate`, `jouleon-sketch`, `jouleon-sketch-parts` | Project format (`.jouleon`), export (CSV), import of SPICE netlists (subset), Gmsh/DXF; surrogate models for sweeps and the optimiser; schematic from the photo of a drawn circuit |
| `jouleon-vcs` | `jouleon-vcs` | Git workspaces for projects and the user's library: commit, sync with any Git host or a folder, merge by meaning, branches, tags ([roadmap/git-in-the-app.md](roadmap/git-in-the-app.md)); no physics |
| `jouleon-ai` | `jouleon-ai`, `jouleon-llm` | Tool definitions (the single source for assistant, MCP, CLI and Python), agent loop; LLM backends (local llama.cpp, Gemini Nano on Android, optional cloud) |
| `jouleon-mcp` | `jouleon-mcp` | MCP server based on `rmcp` |
| `jouleon-python` | `jouleon-py` | Python bindings (PyO3/maturin) |
| `jouleon-app` | `jouleon-ffi`, `app/` | Flutter application (Dart) and its thin `flutter_rust_bridge` layer (data types + calls only, no logic); its version is the product version |
| `jouleon` (umbrella) | `jouleon-cli` | Command line for batch runs and CI tests, reference cases, release pipeline, roadmap and docs |

Every release of the product lists the tags it is built from (compatibility table,
`scripts/pins.sh table`). How agents work across the repositories:
[agents/README.md](agents/README.md#repositories).

## 5. Computation core: electrical and thermal simulation

### 5.1 One solver for both domains

Thermal networks are electrical analogs: power loss corresponds to current,
temperature corresponds to voltage, thermal resistance and thermal capacitance correspond to R
and C. Jouleon therefore uses **one** network solver based on
**modified nodal analysis (MNA)** for both domains:

- sparse matrices, own KLU-style LU decomposition (Gilbert–Peierls, minimum-degree ordering, threshold pivoting; pure Rust without a dependency, since v2.4.0; `faer` was evaluated and rejected because of dependencies and binary size),
- implicit time integration (trapezoidal / BDF2) with step-size control,
- Newton-Raphson for nonlinear parts.

### 5.2 Simulation modes (implement in this order)

1. **Operating-point loss calculation (analytical/averaged):** currents from topology formulas
   (e.g. buck converter, half bridge, B6 inverter with sine PWM) – very fast,
   ideal for mobile and for the AI.
2. **Switching-cycle simulation with ideal switches:** piecewise linear simulation
   (similar to common system simulators for power electronics), losses from characteristic maps
   instead of semiconductor physics. Good ratio of accuracy to speed.
3. **Periodic steady state:** shooting method, so that
   thousands of periods do not have to be simulated.
4. **Long-term thermal simulation:** load profiles (e.g. drive cycles) over minutes to
   hours, with averaged losses per period.
5. Later: detailed semiconductor models (SPICE-like) for individual switching events.

### 5.3 Loss models

| Part | Model |
|------|-------|
| MOSFET / SiC / GaN | Conduction losses through R_DS(on)(T_j, I); switching losses through E_on/E_off(I, U, T_j) characteristic maps from the datasheet; Q_rr / E_rec of the body diode |
| IGBT + diode | U_CE0 + r_CE·I (temperature dependent); E_on/E_off/E_rec characteristic maps |
| Capacitors | ESR(f, T), ripple-current analysis |
| Inductors / transformers | Core losses according to Steinmetz / iGSE; winding losses with skin and proximity effect (Dowell) |
| Traces / busbars | I²R with temperature-dependent resistance |

### 5.4 Electrothermal coupling

Losses depend on the junction temperature, and the temperature depends on the losses.
Jouleon couples both networks in a fixed-point iteration (for modes 1–3) or with an
exchange per time step or period (mode 4). Thermal models:

- Foster and Cauer networks from datasheets (Z_th curves), automatic
  Foster→Cauer conversion,
- heat sinks, thermal interface material, housings and ambient as separate parts,
- later: 2D heat conduction with the FEM module from section 6 (heat sinks, PCB cross-sections).

### 5.5 Validation

- Reference cases with an analytical solution (RC elements, buck converter, Z_th step response),
- comparison with measurement data and established simulators,
- Python reference implementation (NumPy/SciPy) for individual models as a test oracle,
- all reference cases run in CI through `jouleon-cli`.

## 6. Electrodynamic field simulation in 2D

Network models know only lumped quantities. Many losses in power electronics, however,
arise from the **field distribution**: current displacement (skin effect), proximity effect in
windings and busbars, eddy currents in cores, housings and heat sinks. For this,
Jouleon gets its own 2D FEM module `jouleon-fem2d`. 3D is deliberately not a goal; 2D covers
most cross-section problems and also runs on laptops and tablets in seconds.

**Priorities (requirement from Lukas):**

1. **Magnetic field of coils and conductors:** inductance and mutual inductance, skin and
   proximity effect, eddy currents, AC resistance R_ac(f) of windings and busbars.
2. **Capacitances on the PCB and between conductors:** parasitic capacitances
   (switching node against heat sink/ground, layers against each other, winding against winding),
   capacitance matrix of several conductors, field strength for insulation distances.

### 6.1 Geometry types

| Type | Assumption | Examples |
|------|------------|----------|
| **Planar** | Field in x-y, current in z, length l_z | Busbar cross-section, **PCB cross-section with layer stack-up** (traces, copper planes, prepreg/core with ε_r), conductor above heat sink, litz wire in cross-section |
| **Axisymmetric (axial)** | Field in r-z, current in φ | Coils, toroidal cores, transformers with round winding, winding windows of E/ETD/PQ cores (approximation) |

### 6.2 Physical formulations (in this order)

| # | Formulation | Equation (short form) | Result |
|---|-------------|-----------------------|--------|
| F1 | Steady-state current flow field | ∇·(σ∇φ) = 0 | DC current distribution, R_DC of busbars and connectors, current-density hotspots |
| F2 | Magnetostatics | ∇·(ν∇A_z) = −J_z | Inductances, mutual inductances, air gap, saturation (nonlinear B-H with Newton) |
| F3 | **Time-harmonic (eddy current)** | ∇·(ν∇A_z) − jωσA_z = −J_s | Skin and proximity effect, **R_ac(f)**, L(f), eddy-current losses in laminations, heat sinks, shields |
| F4 | **Electrostatics** | ∇·(ε∇φ) = −ρ | **Capacitance matrix** between conductors (PCB traces, layers, windings), switching-node C against heat sink, field strength for insulation distances |
| F5 | Transient magnetodynamics | ∇·(ν∇A_z) − σ ∂A_z/∂t = −J_s | Non-sinusoidal currents, saturation + eddy currents, direct **field-network coupling** |
| F6 | Heat conduction 2D | ∇·(λ∇T) = −q | Temperature field from the loss density (heat sink, PCB, winding cross-section) |

For the priorities, **F2, F3 and F4 are implemented first**; F1 comes almost for free.

All formulations use the same foundation (mesh, elements, assembly, solver); they
differ only in material quantity and boundary conditions. Conductors can be driven with a
**prescribed total current** (constraint per conductor); R and L per
conductor, or the R/L matrix of several conductors, follow directly from this.

### 6.3 Numerics and libraries

| Building block | Implementation |
|----------------|----------------|
| Elements | Linear triangles (P1), later quadratic (P2) for more accurate fields in conductors |
| Meshing | Constrained Delaunay triangulation in Rust (`spade`), adaptive refinement by skin depth δ = √(2/(ωμσ)) and error estimator |
| Linear systems of equations | own CSR matrices with CG (today); sparse LU of the network core or `faer` for complex-valued systems (F3) if needed |
| Nonlinearity | Newton-Raphson with B-H curve (spline), damping |
| Open boundaries | large air region with Dirichlet boundary, later Kelvin transformation |
| Geometry import | DXF (crate `dxf`), Gmsh `.msh` as exchange format (file only, no integration of GPL code) |
| Parametric templates | **Coils/conductors:** round and flat wire winding in the core window, air coil, toroid, busbar, litz wire · **PCB:** layer stack-up with traces and planes, microstrip/stripline, trace-to-trace, switching node above ground/heat sink with insulating foil |
| Display | Flutter: triangle mesh with color scale (|B|, |J|, loss density, T), field lines as contour lines of A_z |

License note: Well-known C meshers such as *Triangle* are not free for commercial use,
Gmsh is GPL. Therefore an own mesher in Rust; Gmsh only optionally as an external program.

### 6.4 Coupling to the loss and thermal models

```
 Network solver (currents i(t)) ──FFT──▶ Harmonics I_k
                                          │
 jouleon-fem2d (F3) ──▶ R_ac(f), L(f) ────┼──▶ P = Σ_k R_ac(f_k) · I_k²   (winding, busbar)
        │                                 │
        └──▶ Loss density p(x,y) ──▶ Thermal network / 2D heat conduction (F6) ──▶ T(x,y)
                     ▲                                                     │
                     └──────────── σ(T), μ(T) (fixed-point iteration) ◀────┘
```

1. **Parameter extraction (standard path):** The field model delivers R_ac(f), L(f), mutual inductances
   and capacitances as tables. Network and loss models use these tables
   (replaces or checks analytical approximations such as Dowell). Fast, also for parameter sweeps.
2. **Parasitic capacitances → network:** The capacitance matrix from F4 is taken over as C parts into the
   circuit model (e.g. C of the switching node against the heat sink). This gives the
   additional switching losses (½·C·U²·f_sw) and the common-mode noise currents.
3. **Loss density → thermal:** The loss density is summed onto nodes of the thermal network
   or fed directly into the 2D heat conduction (F6). Temperature-dependent σ(T)
   (copper approx. +0.39 %/K) closes the loop through the same fixed-point iteration as for T_j.
4. **Direct field-network coupling (later, F5):** Field region as a part in the MNA solver,
   solved together in the time domain – for saturation and strongly non-sinusoidal currents.

### 6.5 Validation

- Analytical: skin effect in a round wire (Bessel solution), conductor in a slot, Dowell curves for
  foil windings, inductance of a toroidal coil, plate capacitor, capacitance and characteristic impedance of microstrip (known approximation formulas).
- Comparison with established free 2D field solvers (e.g. FEMM, Elmer, GetDP) on reference models.
- Convergence studies (error over mesh fineness) automatically in CI.

### 6.6 AI and MCP

New tools (the same for assistant and MCP): `field2d_create_from_template`
(e.g. "busbar 40×5 mm, 300 A, 20 kHz" or "4-layer PCB, 70 µm Cu, switching node 20×10 mm above heat sink"), `field2d_solve`, `field2d_extract_rl`,
`field2d_losses`, `field2d_capacitance`, `field2d_image` (field map as PNG for the explanation). The AI builds geometries from
templates and parameters – it does not draw free geometries without confirmation.

### 6.7 Platforms

Desktop: full function. Mobile: template models up to approx. 20,000–50,000 elements
(seconds range), large models and F5 only on the desktop.

## 7. AI features

### 7.1 What the AI should do

- **Build a circuit:** "half bridge with two SiC MOSFETs, 800 V, 50 A, 20 kHz" → project.
- **Suggest parts:** suitable semiconductors and heat sinks from the library.
- **Datasheet import:** extract values and characteristic curves from PDF datasheets
  (with checking by the user).
- **Explain results:** "Why is T_j 145 °C?" → breakdown of the losses.
- **Optimize:** suggest and evaluate parameter sweeps (switching frequency, R_G, cooling).

### 7.2 Local first

| Level | Implementation |
|-------|----------------|
| Local model | llama.cpp through Rust bindings (`llama-cpp-2`), GGUF models with 1–8 billion parameters; Metal (macOS/iOS), Vulkan/CUDA (Windows/Linux), CPU/Vulkan on Android |
| Platform AI | Optional use of Apple Foundation Models (iOS/macOS) and Gemini Nano (Android), when available |
| Cloud (optional, opt-in) | Anthropic Claude or other providers through the user's API key – for complex tasks; data leaves the device only after consent |
| Without AI | Jouleon is fully usable without any model |

Small local models are unreliable for physics. Therefore the rule is: **The AI never calculates
itself.** It only calls tools of the core (e.g. `run_simulation`, `get_losses`) –
the numbers always come from the solver. The tools are the same as for the MCP server
(section 8), so there is only one tool definition.

## 8. MCP interface

Jouleon provides an **MCP server** (official Rust SDK `rmcp`):

| Transport | Use |
|-----------|-----|
| stdio (`jouleon-cli mcp`) | Claude Desktop, Claude Code, IDEs on the same computer |
| Streamable HTTP on `localhost` | Running desktop app; the agent sees the same project as the user |
| In-process | Built-in AI assistant, also on Android/iOS (no external server there) |

Planned tools (excerpt):

| Tool | Function |
|------|----------|
| `list_components`, `get_component` | Search the part library |
| `create_project`, `add_component`, `connect` | Build the circuit and thermal network |
| `set_operating_point` | Voltage, current, frequency, modulation, ambient temperature |
| `run_simulation` | Start a simulation (mode selectable), returns a job ID |
| `get_losses`, `get_temperatures`, `get_waveform` | Query results |
| `sweep` | Parameter study |
| `field2d_*` | 2D field simulation (section 6.6) |

Resources: projects and results as MCP resources (`jouleon://project/…`).
Prompts: templates such as "create a loss balance" or "size a heat sink".

Optionally later: Jouleon as an **MCP client**, to integrate external servers (e.g. manufacturer
databases).

## 9. Data and formats

- **Project file** `.jouleon`: ZIP with JSON (circuit, parameters) and binary results;
  versioned and with a migration path.
- **Part library:** SQLite, local; library updates as signed packages, importable
  offline.
- **Import:** SPICE netlists (subset), CSV characteristic curves, Z_th data; interfaces to
  common thermal description formats as a later extension.
- **Export:** CSV, PNG/SVG plots, PDF report, optionally HDF5.

## 10. Platform-specific points

| Platform | Note |
|----------|------|
| Windows / Linux | **First target platform**, full function; distribution through MSI/MSIX, AppImage/Flatpak |
| macOS | Only after the finished desktop app (v4.0.0, together with iOS): universal DMG, signed and notarized; until then no macOS jobs in CI and release |
| Android | Flutter build, Rust core as `.so` (cargo-ndk); large simulations in a background service; models downloaded on demand |
| iOS | Flutter build, Rust core as static library/XCFramework; App Store rules: models as on-demand download, no code loading afterwards |
| Web (optional) | `jouleon-core` as WASM, UI through Flutter Web, for a demo in the browser |

On mobile devices the focus is on mode 1 (fast loss calculation), the results view
and the AI assistant. Long simulations are possible, but not the main use case.

## 11. Roadmap

Schedule with dates and milestones: [roadmap.md](roadmap.md).

| Phase | Goal | Content | Duration (rough) |
|-------|------|---------|------------------|
| **0 – Foundation** | Confirm the technology | Cargo workspace, Flutter app with `flutter_rust_bridge`, CI builds Windows/Linux/macOS (Android/iOS build check only), prototype with a large plot, check the licenses of the dependencies | 3–4 weeks |
| **1 – Loss calculator (MVP)** | First benefit | Mode 1 for buck converter, half bridge, B6 inverter; semiconductor loss models; Foster network; T_j coupling; small part library; CLI | 2–3 months |
| **2 – Desktop app** | Usable | Project format, parameter editor, plots, loss balance, PDF export, installer | 2 months |
| **3 – MCP + Python** | Automatable | MCP server (stdio + HTTP), Python package, examples with Claude | 1 month |
| **4 – Transient solver** | More accurate | MNA solver, switching-cycle simulation (mode 2), shooting (mode 3), validation | 3–4 months |
| **5 – 2D field simulation** | Field effects | `jouleon-fem2d`: mesher, F2–F4 (magnetostatics, eddy current, electrostatics) plus F1, templates (coil/winding, busbar, PCB stack-up), R_ac/L and C-matrix extraction, coupling to the loss and thermal models, field maps in the app, validation | 3–4 months |
| **6 – Local AI** | Assistant | llama.cpp integration, tool calls, datasheet import, cloud opt-in | 2 months |
| **7 – Mobile and Apple release** | Everywhere | Mobile UI, Android store release; then macOS and iOS (store release, signing), model download | 2 months |
| **8 – Expansion** | Breadth | Schematic editor, magnetics designer, load profiles (mode 4), F5–F6 (transient field-network coupling, 2D heat conduction), optimizer | ongoing |

Phase 5 depends only on the core (phase 1) and can run in parallel with phase 4.
Phases 3 and 6 can be brought forward if AI and MCP should be visible early – the
core only needs to support mode 1 for this.

## 12. Risks

| Risk | Countermeasure |
|------|----------------|
| Solver accuracy and convergence | Test early with reference cases and measurement data; start with piecewise linear models |
| Datasheet data missing or inaccurate | Clear data models with source information; document interpolation; AI import only with confirmation |
| Rust ↔ Dart bridge (build complexity, versions) | Keep `jouleon-ffi` thin, generate bridge code, build on all platforms in CI; Tauri as plan B (core stays unchanged) |
| Technical plots in Flutter (many data points) | Measure early in the prototype; thin out data in the Rust core (min/max decimation) before handing it over |
| Local LLMs too large / too slow on mobile | Small models, use platform AI, cloud as opt-in; the app works without AI |
| App Store rules (iOS) | Models as a data download, do not load executable plugins afterwards |
| FEM accuracy (mesh quality, skin depth, open boundaries) | Adaptive refinement by δ, convergence studies in CI, comparison with analytical solutions and free reference solvers |
| Effort of the 2D module | Start with F3 (eddy current) and templates, no free CAD drawing at the beginning; 3D explicitly not planned |
| Effort for a small team | Strict MVP focus (phase 1), one language in the core, CI automation |

## 13. Open questions for Lukas

1. Which topologies and parts matter most for the first use case
   (e.g. traction inverter with SiC, DC/DC converter, chargers)?
2. Should Jouleon stay open source (MIT), also for the part library?
3. Are there measurement data or reference simulations for validation?
4. ~~Does mobile or desktop have priority first?~~ Answered: desktop first, Flutter experience available.
5. Is a cloud AI provider wanted as an opt-in, or should it be strictly local only?
6. ~~Which field problems first?~~ Answered: magnetic field of coils/conductors and capacitances on the PCB or between conductors.
