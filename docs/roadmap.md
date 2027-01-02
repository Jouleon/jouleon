# Jouleon – Schedule and milestones

Status: 2026-12-27. This document is the schedule for the roadmap in
[strategy.md §11](strategy.md#11-roadmap). The milestones also exist as
[GitHub Milestones](https://github.com/jouleon/jouleon/milestones) with a due date; they are
generated from [roadmap/milestones.json](roadmap/milestones.json)
(workflow `.github/workflows/roadmap.yml`, runs on every change to the file on `main`).
Whoever moves a date changes it here **and** in `milestones.json`.

## Overview

```mermaid
gantt
    title Jouleon roadmap
    dateFormat YYYY-MM-DD
    axisFormat %m-%d
    tickInterval 1week

    section Done
    Phases 0–4 + FEM core (phase 5 part 1)  :done, p04, 2026-11-27, 2026-11-29
    v0.1.0-alpha                            :milestone, crit, m01, 2026-11-29, 0d

    section Desktop
    Phase 4 follow-up + rest of phase 5     :done, p5, 2026-11-29, 2026-11-29
    v0.2.0-alpha                            :milestone, done, m02, 2026-11-29, 0d
    Beta implementation (installer, onboarding) :done, beta1, 2026-11-29, 2026-11-29
    Desktop beta field test, bug fixes      :beta, 2026-12-07, 2026-12-13
    v0.3.0-beta Desktop beta                :milestone, m03, 2026-12-13, 0d
    Phase 6 local AI (implementation)       :done, p6, 2026-11-30, 2026-11-30
    Phase 6 model test, field test          :p6t, 2026-12-14, 2026-12-23
    v0.4.0-beta Local AI                    :milestone, m04, 2026-12-23, 0d
    Holidays (low capacity)                 :hol, 2026-12-24, 2027-01-06
    Release hardening                       :rc, 2027-01-07, 2027-01-15
    v1.0.0 Desktop app complete             :milestone, crit, m10, 2027-01-15, 0d

    section Mobile
    Android: mobile UI, Play Store build    :and, 2027-01-18, 2027-02-05
    v1.1.0 Android app complete             :milestone, crit, m11, 2027-02-05, 0d
    Play Store closed test (14 days)        :play, 2027-02-05, 2027-02-19

    section Expansion
    2D field extension (F5/F6, field maps)  :done, f56, 2026-12-01, 2026-12-01
    v1.2.0 2D field extended                :milestone, m12, 2027-03-05, 0d
    Phase 8 expansion (implementation)      :done, p8, 2026-12-01, 2026-12-01
    v2.0.0 Expansion                        :milestone, m20, 2027-05-28, 0d
    v2.1.0 Schematic in the project         :milestone, done, m21, 2026-12-01, 0d
    v2.2.0 Components and thermal           :milestone, done, m22, 2026-12-01, 0d
    Bilingual UI + converter templates      :v23, 2026-12-02, 2026-12-11
    v2.3.0 Bilingual UI and templates       :milestone, m23, 2026-12-11, 0d
    Kernel performance (K1–K6)              :v24, 2026-12-14, 2026-12-20
    v2.4.0 Kernel performance               :milestone, m24, 2026-12-20, 0d
    v2.5.0 Web demo                         :milestone, done, m25, 2026-12-07, 0d
    v2.6.0 Plot for simulation results      :milestone, done, m26, 2026-12-07, 0d

    section Closing gaps (plan 2026-12-07)
    v2.7.0 Warnings and safeguards          :milestone, done, m27, 2026-12-07, 0d
    v2.8.0 Android parity                   :milestone, done, m28, 2026-12-07, 0d
    v2.9.0 2D field complete in the app     :milestone, done, m29, 2026-12-08, 0d
    v2.10.0 Magnetics and lifetime          :milestone, done, m210, 2026-12-08, 0d
    v2.11.0 Schematic and converter models  :milestone, done, m211, 2026-12-08, 0d
    v2.12.0 Local AI quality                :milestone, done, m212, 2026-12-09, 0d
    v2.13.0 Parallel sweeps and surrogates  :milestone, done, m213, 2026-12-10, 0d

    section Organisation (plan 2026-12-12, started by Lukas)
    R0 crates packageable, R1–R2 organisation :mr1, 2027-01-07, 2027-01-15
    Go/no-go after R3 (core, fem2d, library)  :milestone, mrg, 2027-01-20, 0d
    R4–R5 io, ai, mcp, python, app            :mr2, 2027-01-20, 2027-01-29
    G0–G2 Git spike, canonical files, merge   :mg1, 2027-01-20, 2027-01-29
    G3–G6 Git sync, tags, branches in the app :mg2, 2027-01-29, 2027-02-10
    R6 wrap-up                                :mr3, 2027-02-08, 2027-02-12
    v3.0.0 Split into repositories + Git      :milestone, m300, 2027-02-12, 0d

    section Assistant as main input (plan 2026-12-22, started by Lukas)
    U0–U3 Side tabs, conversation on the left :ua1, 2027-01-07, 2027-01-29
    v3.3.0 Side tabs                          :milestone, m330, 2027-01-29, 0d
    U4–U7 App actions, commands, saved chats  :ua2, 2027-01-29, 2027-02-26
    v3.4.0 Assistant as the main input        :milestone, m340, 2027-02-26, 0d
    U8–U10 Phone, web demo, completion        :ua3, 2027-02-26, 2027-03-19
    v3.5.0 Assistant-first everywhere         :milestone, m350, 2027-03-19, 0d
    v3.6.0 Controller as a script             :milestone, m360, 2026-12-23, 0d
    v3.7.0 Schematic and plot in the web demo :milestone, m370, 2026-12-24, 0d
    v3.8.0 Controller design :milestone, m380, 2026-12-24, 0d
    v3.9.0 Real switching edges :milestone, m390, 2026-12-25, 0d
    v3.10.0 Inductors, capacitors, real cores :milestone, m3100, 2026-12-25, 0d
    v3.10.1 Shorter 2D field page, outline :milestone, m3101, 2026-12-26, 0d

    section Hand-drawn circuits (plan 2026-12-26, started by Lukas)
    v3.11.0 Import hand-drawn schematics      :milestone, m3110, 2026-12-27, 0d
    v3.11.1 Security fixes, MCP package       :milestone, m3111, 2026-12-27, 0d
    v3.18.0 Recognition on the device         :milestone, m3180, 2027-03-26, 0d

    section EMC (started by Lukas 2026-12-27)
    v3.12.0 Conducted emissions               :milestone, m3120, 2026-12-27, 0d
    v3.13.0 EMC filter design                 :milestone, m3130, 2026-12-28, 0d
    v3.14.0 EMC receiver, mains harmonics     :milestone, m3140, 2026-12-28, 0d
    v3.15.0 Radiated emission estimate        :milestone, m3150, 2026-12-28, 0d
```

**Order (Lukas, 2026-12-27):** the EMC work (v3.13.0, v3.14.0) is finished before the other milestones.
The estimate of the radiated emission (v3.15.0, asked for by Lukas 2026-12-28) comes next; the milestones after it moved up by
one number.

**On hold (decision Lukas, 2026-12-01):** v4.0.0 (Apple apps) and the milestone
*Windows signing and Microsoft Store* have no date and are not in the schedule. Only Lukas
starts them, manually; no agent and no coordinator starts them on their own, not even as the
"next phase" after a completed milestone. At Lukas' request the 2D field extension follows
Android (v1.1.0) as v1.2.0; the Apple apps (macOS + iOS) come last as v4.0.0, after v2.0.0.

## Milestones

| Milestone | Date | Content | Done when |
|-------------|--------|--------|--------------|
| **v0.1.0-alpha – Alpha** | 2026-11-29 ✅ | Phases 0–4, FEM core F1–F4 | Pre-release with desktop packages and Python wheels on GitHub |
| **v0.2.0-alpha – Phase 4/5 completion** | 2026-12-06 ✅ (2026-11-29) | Follow-up from #132; rest of phase 5: field maps in the app, coupling of R_ac/L/C from `jouleon-fem2d` into the loss and thermal model, FEM tools in the app project | All phase 4/5 issues closed, reference cases active |
| **v0.3.0-beta – Desktop beta** | 2026-12-13 (implementation ✅ 2026-11-29, field test open) | Design questions from #100, field test by Lukas, bug fixes, installers (MSI, AppImage), help/onboarding in the app, first validation with measurement data (if data is available) | Lukas can calculate a real project without the CLI |
| **v0.4.0-beta – Local AI** | 2026-12-23 (implementation ✅ 2026-11-30, model test open) | Phase 6: llama.cpp assistant using `jouleon-ai` tools, datasheet import with confirmation, cloud opt-in (issues #158–#163; release notes `docs/releases/v0.4.0-beta.md`) | Assistant answers the example prompts locally, app also runs without a model |
| **v1.0.0 – Desktop app complete** | 2027-01-15 (implementation ✅ 2026-11-30, release run green; field test open) | Windows and Linux; Windows unsigned (signing/Microsoft Store later, decision Lukas 2026-11-30); stable project format, user documentation (`docs/user/`), release process tested (`docs/releasing.md`, release notes `docs/releases/v1.0.0.md`); macOS and iOS follow with v4.0.0 (on hold) | Installers for Windows and Linux tested in the release run, no open `bug` issues with priority high |
| **v1.1.0 – Android app complete** | 2027-02-05 (implementation ✅ 2026-11-30 with issues #175–#177: mobile layout, Android file dialog, background service, local AI on the device, AAB/APK in the release run, store texts in `docs/store/android/`; open: Play account, upload key, 12 testers by Lukas) | Phase 7 Android: mobile UI (mode 1, results, assistant), background calculation, AAB build in CI, Play Console entry | Signed AAB in the closed Play Store test |
| *Android public in the Play Store* | approx. 2027-02-19 | 14 days of closed testing with at least 12 testers (required for private developer accounts), then review | App visible in the Play Store |
| **v1.2.0 – 2D field extended** | 2027-03-05 (implementation ✅ 2026-12-01 with issues #180–#187: F5 coupled to the transient solver, F6 with σ(T) coupling, geometry editor, Gmsh import; release notes `docs/releases/v1.2.0.md`) | F5 transient field-network coupling, F6 2D heat conduction, free geometry input (simple), Gmsh import optional | New reference cases F5/F6 active |
| **Windows signing and Microsoft Store** | on hold, only Lukas starts it manually (decision 2026-12-01; prepared: #209, `docs/roadmap/on-hold.md`) | Sign Windows packages (code-signing certificate or signing by the Store), MSIX package, entry in the Microsoft Partner Center (store texts, privacy URL, age rating), release run creates the Store package; version number is set at the start | App published in the Microsoft Store, installer without SmartScreen warning |
| **v2.0.0 – Expansion** | 2027-05-28 (implementation ✅ 2026-12-01 with issues #191–#202; release notes `docs/releases/v2.0.0.md`) | Phase 8: graphical schematic editor on the MNA netlist model (#196, #199), magnetics designer with core, winding, air gap, Steinmetz/iGSE, Dowell and R_ac/L from the 2D field (#192), load profiles mode 4 as long-term thermal simulation with rainflow counting (#191), optimizer with multi-parameter sweeps, Pareto front and suggestions from the assistant (#193), project format v8 (#197), tools for assistant/MCP/CLI/Python (#198), app pages (#200); follow-ups from #189: saturation in F5 (#194), axisymmetric F5/F6, transient F6, σ(T) per region (#195) | New reference cases (mode 4 against RC step response, magnetics against Dowell, optimizer against closed-form solutions, saturation against 1D magnetic circuit) active, physics review passed |
| **v2.1.0 – Schematic in the project** | ✅ 2026-12-01 (feedback from Lukas on the schematic editor; release notes `docs/releases/v2.1.0.md`) | Project type "Own circuit" with embedded schematic (project format v9), new project from the schematic editor or from a schematic/SPICE file, editor linked directly to the project, zoom/pan in the result plot by touchpad and buttons | Create, save, open and calculate a circuit project; RC check case against closed-form solution |
| **v2.2.0 – Components and thermal for own circuits** | ✅ 2026-12-01 (release notes `docs/releases/v2.2.0.md`) | Library parts on schematic symbols (project format v10), electro-thermal coupling with junction temperatures (fixed point over the circuit simulation), parameter sweep and PDF report for own circuits; schematic editor with touch operation on Android; prepared on-hold milestones (`docs/roadmap/on-hold.md`, #208–#210) | MOSFET, IGBT and diode check cases against closed-form fixed-point solutions, physics review passed |
| **v2.3.0 – Bilingual UI and converter templates** | 2026-12-11 (implementation ✅ 2026-12-02, release open; issues #224–#242, plan in #225; release notes `docs/releases/v2.3.0.md`) | App bilingual German/English (gen-l10n, language selection, all texts, AI answer language; #224, #226–#230); new project templates boost, DAB, full bridge (isolated phase-shift converter), flyback, push-pull, CLLC and bidirectional CLL (after Hillers/Christen/Biela 2012) with mode 1 (where closed formulas exist, resonant as FHA approximation) and mode 2/3; transformer as a circuit element; a stored schematic for **every** template (also buck, half bridge, B6); project format v11 and a template registry in Rust from which the app builds its forms (#225, #231–#242); circuit solver: stiff off-loops with backward Euler, event resolution, period restart | Every template can be created, calculated, saved and loaded in both languages; independent reference cases per topology active, physics review passed |
| **v2.4.0 – Kernel performance and cross-validation** | 2026-12-20 (implementation ✅ 2026-12-07, release open; release notes `docs/releases/v2.4.0.md`; proposal 2026-12-06 from the cross-comparison `benchmarks/xsim`; work instruction `docs/roadmap/v2.4.0-kernel-performance.md`, issues #248–#254) | Sparse LU for MNA and thermal network (K1), fewer refactorisations in the adaptive solver (K2), solver statistics in the result (K3), cross-comparison with ngspice/OpenModelica/Julia-MTK extended by diode, IGBT, transformer and N = 10 000 (K4), performance baseline with regression detection (K5), accuracy at tight tolerances investigated (K6), sampling limit of 10 000 time points removed (K7) | RC chain with 2001 elements ≤ 0.5 s (before: 12.65 s), 20 001 elements ≤ 10 s, small cases not slower, all reference and xsim cases green, physics review passed |
| **v2.5.0 – Web demo (optional)** | ✅ 2026-12-07 (started by Lukas 2026-12-07; release notes `docs/releases/v2.5.0.md`, documentation `docs/web-demo.md`, #208) | `jouleon-ffi` as threaded WebAssembly (without llama.cpp and MCP server), Flutter Web (dart2wasm) with project page, results, sweep, PDF report as download, open/save project by upload/download; published on GitHub Pages from the release run (branch `gh-pages`); split off from v2.0.0 (2026-12-01), version number moved four times | Demo runs in the browser: example projects on the web = native to 4 significant digits, 20-point sweep < 5 s, PDF as download, no request to third-party servers (automatic browser test in CI, Chromium and Firefox) |
| **v2.6.0 – Plot for simulation results** | ✅ 2026-12-07 (request from Lukas 2026-12-07; release notes `docs/releases/v2.6.0.md`, PR #271) | Plot tab shows the curves of project, schematic editor and 2D field transient; computed signals from expressions (e.g. `V(out) - V(out_n)`, `V(out) / I(V_1)`, `I(V_1) * 10`) in the Rust core with derived unit; one chart per unit with shared zoom; cursors A/B with Δ, Δ/Δt, mean, RMS, min, max; notes; export CSV and PNG | Expressions against hand values and closed forms (sine: mean, RMS, derivative, integral); ⟨I(L)⟩ = I_out in steady-state buck; CSV contains all samples |
| **v2.7.0 – Warnings and safeguards** | implemented 2026-12-07 (planned 2026-12-18, from the gap list desktop/Android; release notes [v2.7.0](releases/v2.7.0.md)) | T_j,max per part with warning (#215), B_sat in the material library and saturation warning (#275), limits and warnings of the magnetics design (#276), size limit for project files (#222), token for the MCP server (#214), check model hash (#221) | Each warning triggered by a reference case just below and above the limit; files that are too large or foreign and requests without a token are rejected |
| **v2.8.0 – Android parity** | implemented 2026-12-07 (planned 2027-01-15; release notes [v2.8.0](releases/v2.8.0.md)) | Magnetics designer, load profiles, optimizer and buck calculator in the phone layout (#277), long calculations without the 3-minute limit (#223), limits of the 2D field transient by device (#278); the MCP server stays desktop-only | All pages reachable and usable on the phone, 10-minute calculation runs through in the background (device test Lukas) |
| **v2.9.0 – 2D field complete in the app** | implemented 2026-12-08 (planned 2027-02-05; release notes [v2.9.0](releases/v2.9.0.md)) | Geometry editor with F5 transient, F6 thermal, conductors from several shapes and boundary editor (#279), B-H curve and axisymmetric F5/F6 (#280), Gmsh material assignment, heat flux density as field map, DXF import (#281) | Own geometry = template to 1e-6, toroid and saturation against closed forms, physics review passed |
| **v2.10.0 – Magnetics and lifetime** | implemented 2026-12-08 (planned 2027-02-26; release notes [v2.10.0](releases/v2.10.0.md)) | Transformers with several windings (#282), μ_r drop, Steinmetz(T), DC bias (#283), buck inductor in mode 4 and lifetime models LESIT/Bayerer (#284) | Reference cases against Dowell, leakage inductance, datasheet curves and Bayerer by hand, physics review passed |
| **v2.11.0 – Schematic and converter models** | implemented 2026-12-08 (planned 2027-03-12; release notes [v2.11.0](releases/v2.11.0.md)) | Net highlighting, wires that follow parts, SPICE import IGBT/STEP (#285), sweep and optimizer unified (#286), model limits flyback CCM and resonant converter (#246) | Flyback power balance < 0.1 %, resonant switching current against exact circuit, physics review passed |
| **v2.12.0 – Local AI quality** | implemented 2026-12-09; model evaluation: 6/8 by majority over 3 seeds, target 7/8 missed, follow-up task open (value checks, `tj-step`, `busbar-rl`, v2 prompts; [model-eval.md](assistant/model-eval.md)) (planned 2027-03-26; release notes [v2.12.0](releases/v2.12.0.md)) | Local 7B model on 7/8 check prompts, structured warnings (#173), compact tool set extended by the 2.0 tools (#287) | `jouleon assistant --eval` stable at 7/8 over several runs |
| **v2.13.0 – Parallel sweeps and surrogate models** | implemented 2026-12-10, started by Lukas (#305; release notes [v2.13.0](releases/v2.13.0.md), method [surrogate.md](surrogate.md)); patch [v2.13.1](releases/v2.13.1.md) 2026-12-11: tabs selectable in the settings (default project, schematic, plot), Windows release run repaired; patch [v2.13.2](releases/v2.13.2.md): assistant only when AI is set up | Sweep points in parallel in `jouleon-io` (bit-identical to serial); surrogate-assisted optimization up to 6 parameters with RBF (default) or Burn MLP ensemble, kernel checks every candidate; AI tool `optimize_design`, MCP, CLI `--surrogate`, optimizer page of the app; MSRV 1.95 | Optimum within 1 % of the kernel minimizer with at most 10 % of the kernel runs of a grid; only kernel values in result, report and export |
| **v2.14.0 – Field probe, amplifier, measurement chain and 3D view** | ✅ implemented 2026-12-10 to 2026-12-12 (proposal #308, packages A1–A5; release notes [v2.14.0](releases/v2.14.0.md)); patch [v2.14.1](releases/v2.14.1.md) 2026-12-12: VCVS, VCCS and op-amp (ideal or single-pole) in the schematic editor, field probe in the 2D field tab, measurement chain page; Lukas creates the tag | Field probe in `jouleon-fem2d`, controlled sources and ideal operational amplifier, capacitor loops in the transient solver (#303), axisymmetric electrostatics, measurement chain blocks (sensor, sinc converter), 3D view of the 2D field results, computation time from the Rust core | Reference cases against closed forms, physics review passed |
| **v2.15.0 – Cloud assistant with the Claude subscription** | ✅ implemented 2026-12-13 (#341; release notes [v2.15.0](releases/v2.15.0.md)); patch [v2.15.1](releases/v2.15.1.md) 2026-12-13: fixes and texts from a GUI review (SI-prefix input, stale schematic results, shortcuts, cut labels, German texts, demo pages hidden in release builds); Lukas creates the tag | Desktop: the cloud assistant runs on the user's Claude subscription through their own signed-in Claude Code CLI instead of an API key; API key stays the default; Android API key only | Unit and widget tests (arguments, status, error mapping, cancel, settings switch); manual test with a signed-in Claude Code by Lukas |
| **v2.16.0 – Onboarding from the GUI review** | ✅ implemented 2026-12-13 (release notes [v2.16.0](releases/v2.16.0.md)); Lukas creates the tag | Start page "More tools" with the hidden pages, examples open on their page (analytic ones calculated), explained empty pages, descriptive form labels, clickable user guide and first steps in the help, range checks at the fields, newest run on the plot page, tab switches in the settings, wired flyback and push-pull schematics | Widget tests for each change; the flyback and push-pull schematics build the template circuits (same connectivity and mode-3 losses) |
| **v2.17.0 – Schematic editor and forms from the GUI review** | ✅ implemented 2026-12-13 (release notes [v2.17.0](releases/v2.17.0.md)); patch [v2.17.1](releases/v2.17.1.md) 2026-12-14: readable device names in results and load profile, part keys in the schematic editor without a click, A_e and V_e typed in mm² and mm³ (#346–#348); Lukas creates the tag | Undo/redo in the project form, losses before the solver details, one prefix per loss-table column, template tiles with Cancel in the "New" dialog, palette with symbols and keys, part values in the schematic, missing connections shown quietly while drawing, File menu and context menu in the schematic editor, strong selection colour, larger result area after a run, PWL input check, field 2D zoomed to the conductors, lengths in mm, one input-field style, one axis per unit in the load profile | Widget tests for each change; no physics change |
| **v3.0.0 – Split into several repositories and Git support** | 2027-02-12 (plan 2026-12-12, request from Lukas; Git support added 2026-12-14, issues #351–#357, plan [git-in-the-app.md](roadmap/git-in-the-app.md); only Lukas starts it; issues #319–#325; plan [multi-repo-strategy.md](roadmap/multi-repo-strategy.md)); **split R0–R6 done 2026-12-19 to 2026-12-20** (all repositories public in the organisation `jouleon`); **Git support G0–G6 built 2026-12-20** (new building block `jouleon-vcs`); release notes [v3.0.0](releases/v3.0.0.md) 2026-12-20 with jouleon-core 3.1.0 pinned in every repository; open: field test of the GitHub sign-in on two devices (#357); Lukas creates the tag | Jouleon in its own GitHub organisation `jouleon`: building blocks `jouleon-core`, `jouleon-fem2d`, `jouleon-library`, `jouleon-io` (+ surrogate), `jouleon-ai` (+ llm), `jouleon-mcp`, `jouleon-python`, `jouleon-app` (Flutter + `jouleon-ffi`) as separate public repositories and Cargo packages with their own SemVer version (Git tags first, crates.io after the licence tasks); umbrella repository `jouleon` (today's repository, transferred) with CLI, pins, reference cases, roadmap and release pipeline; repository `jouleon-ci` with shared workflows; GitHub Project "Jouleon Roadmap" across all repositories; go/no-go by Lukas after the lower building blocks; **Git support in the app** (G0–G6): projects and own library in a Git workspace synced between desktop and Android, semantic merge by id, releases of projects and library through tags with version compare, team work through branches with history and pull requests, new building block `jouleon-vcs` (pure-Rust `gix`) | Release v3.0.0 from the set of repositories with compatibility table, all reference cases green on the pinned versions, release packages like v2.14.x; two devices sync one project through a private GitHub repo, tagged versions can be compared |
| **v3.1.0 – L/C from model parameters in the assistant and the app** | ✅ implemented 2026-12-21 (request from Lukas; release notes [v3.1.0](releases/v3.1.0.md)); Lukas creates the tag | jouleon-core 3.1.0 (`passives`, `topology::filter`) reachable as the tools `lc_from_parameters` and `converter_filter_design` (jouleon-ai 3.2.0, also in the compact set of the local model and Gemini Nano), L/C calculator next to the L and C fields of the app, assistant answers selectable with a copy button | Tools callable from the assistant on desktop and Android; L/C calculator writes the result into the field |
| **v3.2.0 – Git support completed** | ✅ implemented 2026-12-22 (request from Lukas; release notes [v3.2.0](releases/v3.2.0.md)); Lukas creates the tag; open: field test (#357) | Follow-ups of the Git support: jouleon-vcs 3.0.2 without data loss when a file is saved or the app is killed during a pull, released versions read-only in the project editor, results of two versions side by side, pull requests and releases created on GitHub from the app, background sync on Android (off by default), no crash after very short calculations on Android (#339, #350) | A pull never overwrites or undoes a saved change; a released version can be calculated and compared without touching the project file |
| **v3.3.0 – Side tabs** | ✅ implemented 2026-12-22 (planned 2027-01-29, request from Lukas; release notes [v3.3.0](releases/v3.3.0.md)); Lukas creates the tag; open: try-out on Windows (the classic layout stayed the default until v3.4.0; concept and steps U0–U10 in [assistant-first-ui.md](roadmap/assistant-first-ui.md); issues #376–#379) | U0–U3: conversation on the left, every page as a tab in a side panel on the right that opens by itself for new results; pages lay themselves out by the width of their pane; classic layout selectable | The examples can be opened, calculated and shown in both layouts; every view without overflow at 480, 720 and 1200 px pane width |
| **v3.4.0 – Assistant as the main input** | ✅ implemented 2026-12-22 (planned 2027-02-26, issues #380–#383; release notes [v3.4.0](releases/v3.4.0.md); differences from the concept in [§11](roadmap/assistant-first-ui.md#differences-from-the-concept-in-v340)); Lukas creates the tag; open: evaluation with a cloud model (#383), try-out on Windows | U4–U7: the assistant operates the app through actions defined once in `jouleon-ai` (new project, change values, calculate, open a view, plot, undo); change cards with old and new values; the same actions as commands without AI; saved conversations; new layout becomes the default | Every action works by word, command and click and is undoable; cloud model at least 9 of 10 action prompts, local model measured |
| **v3.5.0 – Assistant-first on phone and web, completion** | ✅ implemented 2026-12-23 (planned 2027-03-19, issues #384–#386; release notes [v3.5.0](releases/v3.5.0.md); differences from the concept in [§11](roadmap/assistant-first-ui.md#differences-from-the-concept-in-v350)); Lukas creates the tag; open: field test by Lukas on desktop and phone (#386) | U8–U10: conversation as start page on the phone with full-screen tabs, new shell in the web demo (commands, no AI), user guide, store texts, classic layout removed | Field test by Lukas: one real project from the first question to the PDF report, on desktop and phone |
| **v3.6.0 – Digital controller as a script** | ✅ implemented 2026-12-23 (asked for by Lukas; release notes [v3.6.0](releases/v3.6.0.md)); Lukas creates the tag | Closed loop in the transient analysis: sampled controller in the core, Rhai script in the project (format 14), PI and PID templates, script editor in the app and the web demo, assistant and tools, example project; C controller over Python as an example | The controlled buck holds 12 V through a load step; duty cycle equal to the volt-second balance; the same project runs on desktop and in the web demo |
| **v3.7.0 – Schematic and plot in the web demo** | ✅ implemented 2026-12-24 (asked for by Lukas; release notes [v3.7.0](releases/v3.7.0.md)); Lukas creates the tag | Schematic editor, own circuits and plot page in the browser, schematic and SPICE files by upload and download, question before unsaved work is lost; schematic and plot open as tabs with every project (switch in the settings); a schematic opens completely in view on every platform | The controlled buck shows its schematic and curves in the web demo; browser test in Chromium and Firefox green, web results = native |
| **v3.8.0 – Controller design** | ✅ implemented 2026-12-24 (asked for by Lukas; release notes [v3.8.0](releases/v3.8.0.md)); Lukas creates the tag | Tool `controller_design`: gains of a PI or PID voltage controller for buck and boost from L, C, load, sampling time and delay, with phase and gain margin; deviation and settling time of load steps in the result of a run; the assistant designs, inserts and checks; language model in the web demo | Figures agree with an independent oracle and with the switched simulation |
| **v3.9.0 – Real switching edges** | ✅ implemented 2026-12-25 (asked for by Lukas; release notes [v3.9.0](releases/v3.9.0.md)); Lukas creates the tag | Detailed MOSFET model in the core (channel, voltage-dependent capacitances, body diode with recovery, gate drive, package inductances); one edge of an ideal run calculated again; double-pulse test; import of PLECS loss models; the first real parts of the library (G3R40MT12K, G3F25MT06K); the same as tools for the assistant, MCP and Python (part of #315: B6, C3) | Energies, slopes and peaks agree with ngspice; comparison with the datasheets of the two parts |
| **v3.10.0 – Inductors, capacitors and real cores** | ✅ implemented 2026-12-25 (asked for by Lukas; release notes [v3.10.0](releases/v3.10.0.md)); Lukas creates the tag | Filter inductor of boost, half bridge, full bridge and push-pull with its losses in the balance (#398); RMS current, ESR loss and ripple of the output capacitor (#399); 13 materials and 19 cores of Magnetics in the library; fringing in the L/C calculator; full bridge with a large leakage inductance; full-bridge example with the two Navitas MOSFETs; corrected MOSFET and IGBT symbols; project format 15 | Closed forms, independent oracles and the simulated circuits agree; the full-bridge example agrees with a hand calculation |
| **v3.10.1 – Shorter 2D field page and an outline for long pages** | ✅ implemented 2026-12-26 (asked for by Lukas; release notes [v3.10.1](releases/v3.10.1.md)); Lukas creates the tag | App and benchmark only: closed rows for the shapes and conductors of a large 2D geometry; outline at the right edge of long pages in one column; inductor design into the loss balance with one click; input fields of the 2D field page show the right value; GeckoCIRCUITS as a further simulator in the cross-simulator benchmark | App tests at phone size; copied inductor values agree with hand values; open: try-out on a real phone |
| **v3.11.0 – Import hand-drawn schematics** | ✅ implemented 2026-12-27 (asked for by Lukas 2026-12-26; release notes [v3.11.0](releases/v3.11.0.md); plan and measurements in [hand-drawn-schematics.md](roadmap/hand-drawn-schematics.md); #406–#408, #410 done; #405, own sketches, moved to v3.18.0); Lukas creates the tag | A photo of a circuit on paper becomes an editable schematic: the wires are followed in plain Rust, the parts are tapped or read by Claude after consent, open questions are answered next to the photo; the ten converter templates are recognised in a schematic; tool `propose_schematic` for the assistant, MCP and Python | A sketch becomes a running project without AI |
| **v3.11.1 – Security fixes and MCP package** | ✅ implemented 2026-12-27 (asked for by Lukas; release notes [v3.11.1](releases/v3.11.1.md)); Lukas creates the tag | Fixes from a security review of Git workspaces, file tools, cloud backend, circuit runs and MCP server. New circuits over MCP (`schematic_create`), an MCP package for Claude Desktop and the program `jouleon` in every release, step-by-step guide in the wiki | Each fix has tests of its own; results of the reference cases unchanged |
| **v3.12.0 – Conducted emissions** | ✅ implemented 2026-12-27 (asked for by Lukas; issues #435–#439; release notes [v3.12.0](releases/v3.12.0.md)); Lukas creates the tag | Page "EMC": disturbance voltage of a drawn converter at an artificial network from 150 kHz to 30 MHz, common and differential mode, limits of CISPR 11 and 47 CFR 15.107 with margins, real switching edges, parasitic values of the parts, measured curve from a CSV file; tool `conducted_emission` for the assistant, MCP and Python; project format 16 | A half bridge at two networks agrees with ngspice within 0.2 dB; open: comparison with a measured converter |
| **v3.13.0 – EMC filter design** | ✅ implemented 2026-12-28 (asked for by Lukas; issues #442–#447; release notes [v3.13.0](releases/v3.13.0.md)); Lukas creates the tag | From a level above the limit to a filter: filter assistant on the page "EMC", frequency response, common-mode choke, losses and temperature of the filter, disturbance against switching losses, real edges for transformers and IGBTs; tools `emc_filter_design`, `emc_filter_response`, `emc_trade_off`; project format 17 | The example half bridge comes below the limit in the new calculation; a full bridge with transformer and a half bridge with IGBTs agree with ngspice |
| **v3.14.0 – EMC receiver, mains harmonics and stray field** | ✅ implemented 2026-12-28 (asked for by Lukas; issues #448–#450, #419, #420; release notes [v3.14.0](releases/v3.14.0.md)); Lukas creates the tag | Completes the EMC work: calculated receiver with peak, quasi-peak and average detector for sine PWM, PFC and mains rectifiers; spectrum with THD, active and reactive power and power factor in the plot; mains harmonics next to the limits of IEC 61000-3-2 and -3-12; stray field and induced voltage from the 2D field; tools `signal_analysis` and `field2d_stray_field` | Receiver against the pulse response table of CISPR 16-1-1, rectifier against an own integration, stray field against closed forms; open: comparison with a measured converter |
| **v3.15.0 – Radiated emission estimate** | ✅ steps 1 to 4 and 7 of #453 implemented 2026-12-28 (asked for by Lukas; release notes [v3.15.0](releases/v3.15.0.md)); Lukas creates the tag; steps 5 and 6 (receiver with 120 kHz, current from the schematic up to 300 MHz) follow in [v3.15.1](releases/v3.15.1.md), implemented 2026-12-28; bug fixes from the reviews of 2026-12-27 and 2026-12-28 in [v3.15.2](releases/v3.15.2.md) | Section "Radiated (estimate)" on the page "EMC" from 30 MHz to 300 MHz: allowed current of cables and loops at 1 m, 3 m and 10 m, field strength from a measured current (CSV in dBµA), limits of UN R10, CISPR 11 and 47 CFR 15.109; tool `radiated_emission` for the assistant, MCP and Python; project format 18 | Field of a cable against an own calculation with potentials within 0.1 dB and against NEC-2 (about 1 dB up to 150 MHz, up to 5 dB above); currents from the schematic against ngspice within 0.3 dB, 1 dB at a resonance at 300 MHz; open: comparison with a measurement |
| **v3.16.0 – Junction temperature over time and non-linear passives** | ✅ implemented 2026-12-28 (#421–#424; release notes [v3.16.0](releases/v3.16.0.md)); Lukas creates the tag; faster 2D field solver and EMC analysis in [v3.16.1](releases/v3.16.1.md), faster simulation of switched circuits in [v3.16.2](releases/v3.16.2.md) | T_j(t) of own circuits in the time-domain simulation and in load profiles, own thermal networks, saturating inductors and voltage-dependent capacitors in the switched circuit | temperatures of a B6 phase leg and of two chips on a drawn heat sink agree with independent calculations (reference cases `thermal/junction-over-time-two-chips`, `thermal/drawn-heatsink-two-chips`) |
| **v3.17.0 – Control beyond the duty cycle and thyristors** | ✅ implemented 2026-12-29 (asked for by Lukas; issues #425–#427; release notes [v3.17.0](releases/v3.17.0.md)); Lukas creates the tag | Controllers that set frequency, phase shift, switch states and comparator thresholds, comparators located in time, junction temperature as a measured value; thyristor with firing angle and check of the turn-off time; view "Bode plot" with response, impedances and loop gain of the switched circuit; tool `circuit_frequency_response`; project format 21 | Hysteresis buck at its closed-form frequency; thyristor bridges at V_d0·cos α with the commutation notch; Bode data of a switched buck against the closed form (reference cases `transient/thyristor-half-wave-rl`, `control/buck-frequency-response`) |
| **v3.17.1 – Missing switching losses and faster calculations** | built 2026-12-29 (asked for by Lukas; release notes [v3.17.1](releases/v3.17.1.md)); Lukas creates the tag | Exact steady state of the CLLC and bidirectional CLL in the analytic mode; turn-on energy and recovery of the push-pull, flyback and full bridge; switching energies over the temperature; faster search for T_j, L(I) and surrogate; project format 22 | Analytic mode and simulation agree within 1.5 % for the example converters; nine reference cases with independent oracles |
| **v3.17.2 – Turn-on energy matches the freewheeling device** | built 2026-12-30 (asked for by Lukas; #466; release notes [v3.17.2](releases/v3.17.2.md)); Lukas creates the tag | A MOSFET states the freewheeling diode of its E_on test and, if the datasheet has it, a second E_on for the other kind. Analytic mode, simulation and own circuits take the energy that fits the freewheeling device of the converter, or keep the known one and say in which direction it is off. The loss table says where the recovery is counted; project format 23 | Boost with a SiC Schottky diode and buck with GaN HEMTs against independent oracles; analytic mode and simulation agree; parts without the new data give the same losses as before |
| **v3.17.3 – Faster circuit simulation** | built 2026-12-30 (asked for by Lukas; release notes [v3.17.3](releases/v3.17.3.md)); Lukas creates the tag | Less solver time for the switched circuit in the time domain and the steady state and for large networks (jouleon/jouleon-core#26); no new functions, same file formats | Same results as v3.17.2 in 384 random converter runs and all reference cases |
| **v3.17.4 – Thermal networks on their own** | built 2026-12-31 (asked for by Lukas; release notes [v3.17.4](releases/v3.17.4.md)); Lukas creates the tag | A drawn thermal network without semiconductor gives its temperatures over time, also without any circuit and directly with "Simulate" in the schematic editor; heat capacity and heat source have a second pin that closes the circuit; same file formats | Two heat capacities with one heat source agree with the closed form (rel 1e-9) |
| **v3.17.5 – How a result was calculated** | built 2027-01-01 (asked for by Lukas; release notes [v3.17.5](releases/v3.17.5.md)); Lukas creates the tag | A book symbol next to each result explains the calculation that was made; 57 articles in English and German from the repository jouleon-encyclopedia, with the solution methods and the calculation core; no change of the calculation | Every article exists in both languages, every link between articles works; about half of the articles compared thoroughly with the source code |
| **v3.17.6 – Chat bubble and colour themes** | built 2027-01-02 (asked for by Lukas; release notes [v3.17.6](releases/v3.17.6.md)); Lukas creates the tag | On Android the conversation, the help and the articles open from a movable bubble above the tabs; colour theme System, Light, Dark or Future (default) with the colours of jouleon-android; no change of the calculation | Widget tests of the bubble and the themes; not yet tried on a real phone |
| **v3.17.7 – Resistor as heat source** | built 2027-01-02 (#474, asked for by Lukas; release notes [v3.17.7](releases/v3.17.7.md)); Lukas creates the tag | The losses of a resistor heat the drawn thermal network, in the steady state, over time and in a load profile, alone or on one heat sink with semiconductors; optional temperature coefficient; project format 24 | Closed forms for DC, duty cycle, sine, heating and the feedback of the temperature; thermal runaway is an error |
| **v3.18.0 – Offline recognition of hand-drawn parts** | 2027-03-26 (planned as v3.12.0 until 2026-12-27; #409, and #405: measure on own sketches of Lukas; waits for these sketches) | Own small detector for the parts, inference in plain Rust on desktop and Android. | The targets of the plan are met without a network connection; no wrong connection without a question on own sketches of Lukas |
| **v3.19.0 – Larger schematics** | planned, started only by Lukas (#428–#431) | Global parameters, subcircuits and control blocks in the schematic, smaller gaps to GeckoCIRCUITS | see the issues |
| **Electric drives (version open)** | planned, started only by Lukas (#432, #433) | Motor operating point for the B6 inverter from torque and speed, then electric machines as parts in the schematic | see the issues |
| **v4.0.0 – Apple apps complete (macOS + iOS)** | on hold, only Lukas starts it manually (decision 2026-12-01; prepared: #210, `docs/roadmap/on-hold.md`) | macOS and iOS support only after the finished desktop app (decision Lukas, 2026-11-30): switch the macOS build (universal, signed, notarized, DMG) and CI jobs back on, llama.cpp link on Apple (OpenSSL in cpp-httplib, Metal); phase 7 iOS: XCFramework, TestFlight, App Store review (models as download) | Signed DMG and app in TestFlight or in the App Store |

## Assumptions of the estimate

**Development:** Agent waves with the Claude Max subscription; Lukas reviews, tests and decides.

- **Pace so far:** Phases 0–4 and the FEM core were done in three days
  (2026-11-27 to 2026-11-29, PRs #2–#131). That was pure core and app logic that can be
  checked automatically with reference cases.
- **Usage limits:** The waves hit limits almost daily (5-hour window, weekly and monthly limit;
  e.g. stop on 2026-11-29 until the reset). The plan therefore assumes about **4–5 productive
  agent days per week** and **2–3 days per smaller phase** instead of one phase per day.
- **CI budget:** few, larger PRs; Windows jobs only on `main` or with label `ci:full`.
  macOS and iOS jobs are switched off until v4.0.0. A release run (all platforms and wheels)
  costs much more than a PR.
- **Human bottlenecks** set the pace from the beta on, not the agents:
  - Field test and feedback from Lukas (beta, AI quality).
  - **Signing:** v1.0 stays unsigned (decision Lukas, 2026-11-30); Windows signing and
    Microsoft Store are a separate milestone (on hold, started by Lukas). Apple Developer
    Program (99 USD/year) only for v4.0.0 (on hold).
  - **Play Store:** Google Play account (25 USD one-time) and 12 testers for 14 days.
  - **App Store:** Review duration cannot be planned (usually 1–3 days, rejections possible).
  - **Real devices:** Performance on Android/iOS and 60 fps in the plot can only be checked on
    real hardware.
- **Holidays** 2026-12-24 to 2027-01-06 are planned with low capacity.
- **Buffer:** Every date from v0.3.0 on contains about 30 % buffer. If a date slips, the
  following milestones move; the order stays.

## Dependencies

- Android, macOS and iOS build on the desktop app 1.0 (Windows, Linux) (same Flutter code,
  separate mobile UI). The Rust core runs in the CI build check for `aarch64-linux-android`;
  the iOS check is switched off until v4.0.0 like all Apple jobs.
- The local AI (v0.4.0) is planned for desktop 1.0; on mobile it comes with small models as a
  download.
- The 2D field extension (v1.2.0) depends only on the core; it runs in parallel with the closed
  Play Store test of v1.1.0.
- The split into several repositories (v3.0.0) needs the new organisation `jouleon` (public repos) before
  R2 (Lukas, #320) and the licence tasks #256–#261 for crates.io. Its Git support (G0–G6)
  needs the `jouleon-io`/`jouleon-library` repos (R4) for G1–G2 and the app repo (R5) for G4–G6. No large feature waves should
  run in parallel during R3–R5, because folders move.

- The assistant as the main input (v3.3.0 to v3.5.0) rebuilds the app shell. The Git follow-ups
  that are already on `main` (jouleon-app #9, jouleon-vcs 3.0.2 with fixes against data loss on
  pull) ship before it; v3.2.0 is kept free for them. No other large change to the app pages
  should run in parallel with U1–U3.

## Maintenance

- New issues get the matching milestone when created (in the issue form on the right, or in
  `milestones.json` under `issues`).
- After every milestone: tag the release (`vX.Y.Z` or `vX.Y.Z-beta`), release notes under
  `docs/releases/<tag>.md`, update the dates in this document.
- With v3.0.0 the GitHub Project "Jouleon Roadmap" comes to the organisation `jouleon` (all Jouleon repositories).
  Until then a GitHub Project with a roadmap view is optional: in GitHub *Projects → New project →
  Roadmap*, add the issues of the repository, group by *Milestone*. The timeline then takes the
  due dates of the milestones.
