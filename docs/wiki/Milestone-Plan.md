# Milestone plan

As of 22 December 2026. Source: [docs/roadmap.md](https://github.com/jouleon/jouleon/blob/main/docs/roadmap.md)
and [docs/roadmap/milestones.json](https://github.com/jouleon/jouleon/blob/main/docs/roadmap/milestones.json),
which the workflow `roadmap.yml` syncs to the [GitHub milestones](https://github.com/jouleon/jouleon/milestones).
Release notes for every version are in [docs/releases/](https://github.com/jouleon/jouleon/tree/main/docs/releases).

**Status legend:** ✅ done · 🟢 implemented, release or field test still open · 🔨 in progress ·
📅 planned · ⏸️ on hold (started only manually by Lukas)

Development runs in agent waves much faster than the original schedule, so many milestones were
implemented weeks before their planned date. The planned dates stay as buffer for the human steps:
field tests, store accounts, device tests and release tags.

## Timeline

```mermaid
gantt
    title Jouleon roadmap
    dateFormat YYYY-MM-DD
    axisFormat %d %b

    section Foundation
    Phases 0–4 + FEM core              :done, p04, 2026-11-27, 2026-11-29
    v0.1.0-alpha                       :milestone, done, m01, 2026-11-29, 0d
    v0.2.0-alpha                       :milestone, done, m02, 2026-11-29, 0d

    section Desktop
    Desktop beta field test            :beta, 2026-12-07, 2026-12-13
    v0.3.0-beta Desktop beta           :milestone, m03, 2026-12-13, 0d
    Local AI model test                :p6t, 2026-12-14, 2026-12-23
    v0.4.0-beta Local AI               :milestone, m04, 2026-12-23, 0d
    Holidays (low capacity)            :hol, 2026-12-24, 2027-01-06
    Release hardening                  :rc, 2027-01-07, 2027-01-15
    v1.0.0 Desktop app finished        :milestone, crit, m10, 2027-01-15, 0d

    section Mobile
    v1.1.0 Android app finished        :milestone, crit, m11, 2027-02-05, 0d
    Play Store closed test (14 days)   :play, 2027-02-05, 2027-02-19

    section Extension
    v1.2.0 2D field extended           :milestone, m12, 2027-03-05, 0d
    v2.0.0 Extension                   :milestone, m20, 2027-05-28, 0d
    v2.1.0 – v2.13.0 (implemented)     :done, v2x, 2026-12-01, 2026-12-10
    v2.3.0 Bilingual + templates       :milestone, m23, 2026-12-11, 0d
    v2.7.0 Warnings and safeguards     :milestone, m27, 2026-12-18, 0d
    v2.4.0 Kernel performance          :milestone, m24, 2026-12-20, 0d
    v2.8.0 Android parity              :milestone, m28, 2027-01-15, 0d
    v2.9.0 2D field in the app         :milestone, m29, 2027-02-05, 0d

    section Next
    v2.10.0 Magnetics and lifetime     :milestone, m210, 2027-02-26, 0d
    v2.11.0 Schematic + converter models :milestone, m211, 2027-03-12, 0d
    v2.12.0 Local AI quality           :milestone, m212, 2027-03-26, 0d

    section Organisation
    v3.0.0 Split into repositories + Git :milestone, m300, 2027-02-12, 0d

    section Assistant as main input
    v3.3.0 Side tabs                   :milestone, m330, 2027-01-29, 0d
    v3.4.0 Assistant as main input     :milestone, m340, 2027-02-26, 0d
    v3.5.0 Phone, web demo, completion :milestone, m350, 2027-03-19, 0d
    v3.6.0 Controller as a script      :milestone, m360, 2026-12-23, 0d
    v3.7.0 Schematic, plot in web demo :milestone, m370, 2026-12-24, 0d
    v3.8.0 Controller design :milestone, m380, 2026-12-24, 0d
    v3.9.0 Real switching edges :milestone, m390, 2026-12-25, 0d
    v3.10.0 Inductors, real cores :milestone, m3100, 2026-12-25, 0d
    v3.10.1 Shorter 2D field page, outline :milestone, m3101, 2026-12-26, 0d
    v3.11.0 Hand-drawn schematics :milestone, m3110, 2026-12-27, 0d
    v3.11.1 Security fixes, MCP package :milestone, m3111, 2026-12-27, 0d
    v3.12.0 Conducted emissions (EMC) :milestone, m3120, 2026-12-27, 0d
    v3.13.0 EMC filter design :milestone, m3130, 2026-12-28, 0d
    v3.14.0 EMC receiver, mains harmonics :milestone, m3140, 2026-12-28, 0d
    v3.15.0 Radiated emission estimate :milestone, m3150, 2026-12-28, 0d
    v3.17.0 Control, thyristors, Bode :milestone, m3170, 2026-12-29, 0d
    v3.18.0 Recognition on device :milestone, m3180, 2027-03-26, 0d
```

*Milestones without a date (v2.5.0, v2.6.0, v3.16.0 done; v3.19.0 and electric drives planned;
Windows signing and v4.0.0 on hold) are not in
the chart.*

## Milestones

| Milestone | Planned date | Status | Content | Done when |
|-----------|--------------|--------|---------|-----------|
| **v0.1.0-alpha – Alpha** | 29 Nov 2026 | ✅ released | Phases 0–4 (scaffold, analytic loss calculator, thermal models, MCP + Python, transient solver), FEM core F1–F4 | Pre-release with desktop packages and Python wheels on GitHub |
| **v0.2.0-alpha – Round off phases 4/5** | 6 Dec 2026 | ✅ released 29 Nov | Phase 4 follow-ups; field maps in the app, R_ac/L/C from `jouleon-fem2d` coupled into loss and thermal models, FEM tools in the app project | All phase 4/5 issues closed, reference cases active |
| **v0.3.0-beta – Desktop beta** | 13 Dec 2026 | 🟢 implemented 29 Nov, field test open (#153) | Installers (MSI, AppImage), in-app help and onboarding, bug fixes, first measurement validation | Lukas can calculate a real project without the CLI |
| **v0.4.0-beta – Local AI** | 23 Dec 2026 | 🟢 implemented 30 Nov, model test open | Phase 6: llama.cpp assistant on top of the `jouleon-ai` tools, datasheet import with confirmation, cloud opt-in | Assistant answers the example prompts locally; app works without a model |
| **v1.0.0 – Desktop app finished** | 15 Jan 2027 | 🟢 implemented 30 Nov, field test open | Windows and Linux (unsigned), stable project format, user guide (`docs/user/`), tested release process | Installers for Windows and Linux tested in the release run, no open high-priority bugs |
| **v1.1.0 – Android app finished** | 5 Feb 2027 | 🟢 released, Play Store steps open | Phase 7 Android: mobile layout, Android file dialog, background calculation, local AI on the device (Gemini Nano), AAB/APK in the release run, store texts | Signed AAB in the closed Play Store test; open: Play account, upload key, 12 testers, device test |
| *Android public in the Play Store* | ~19 Feb 2027 | 📅 | 14-day closed test with at least 12 testers, then review | App visible in the Play Store |
| **v1.2.0 – 2D field extended** | 5 Mar 2027 | 🟢 implemented 1 Dec | F5 transient field–circuit coupling, F6 2D heat conduction with σ(T), simple geometry editor, optional Gmsh import | New F5/F6 reference cases active |
| **v2.0.0 – Extension** | 28 May 2027 | ✅ released (implemented 1 Dec) | Phase 8: graphical schematic editor on the MNA netlist, magnetics designer (core, winding, air gap, Steinmetz/iGSE, Dowell, R_ac/L from the field solver), load profiles (mode 4) with rainflow counting, optimizer with multi-parameter sweeps and Pareto front, saturation in F5, axisymmetric F5/F6, transient F6 | Reference cases (mode 4 vs. RC step response, magnetics vs. Dowell, optimizer vs. closed forms, saturation vs. 1D magnetic circuit) active, physics review passed |
| **v2.1.0 – Schematic in the project** | 1 Dec 2026 | ✅ done | Project type "own circuit" with embedded schematic, new project from the schematic editor or a schematic/SPICE file, touchpad zoom and pan in the result plot | Create, save, open and calculate a circuit project; RC test case vs. closed form |
| **v2.2.0 – Parts and thermal model for own circuits** | 1 Dec 2026 | ✅ released | Library parts on schematic symbols, electro-thermal coupling with junction temperatures, parameter sweep and PDF report for own circuits, touch schematic editor on Android | MOSFET, IGBT and diode test cases vs. closed-form fixed-point solutions, physics review passed |
| **v2.3.0 – Bilingual app and converter templates** | 11 Dec 2026 | ✅ released | App in German and English; new templates boost, DAB, phase-shifted full bridge, flyback, push-pull, CLLC, bidirectional CLL; stored schematic for every template; transformer as circuit element; template registry in Rust | Every template can be created, calculated, saved and loaded in both languages; independent reference cases per topology |
| **v2.4.0 – Kernel performance and cross-validation** | 20 Dec 2026 | 🟢 implemented 7 Dec | Sparse LU for MNA and thermal networks, fewer refactorisations, solver statistics, cross-simulator benchmark (ngspice, OpenModelica, Julia/MTK) extended, performance baseline, no 10 000-sample limit | RC chain with 2001 elements ≤ 0.5 s (before 12.65 s), 20 001 elements ≤ 10 s |
| **v2.5.0 – Web demo** | – | 🟢 implemented 7 Dec | Core as threaded WebAssembly, Flutter Web with project page, results, sweep and PDF download; published on GitHub Pages from the release run | Web results = native to 4 significant digits, 20-point sweep < 5 s, no requests to other servers |
| **v2.6.0 – Plot for simulation results** | – | 🟢 implemented 7 Dec | Plot page with curves from project, schematic and field transient; computed signals from expressions with derived unit; cursors A/B with statistics; notes; CSV/PNG export | Expressions vs. hand values and closed forms |
| **v2.7.0 – Warnings and safeguards** | 18 Dec 2026 | 🟢 implemented 7 Dec | T_j,max warning per part, B_sat and saturation warning, magnetics design limits, project file size limit, MCP server token, model hash check | Every warning triggered by a reference case just below and above the limit |
| **v2.8.0 – Android parity** | 15 Jan 2027 | 🟢 implemented 7 Dec, device test open | Magnetics designer, load profiles, optimizer and buck calculator in the phone layout; long calculations without the 3-minute limit; field transient limits by device memory | All pages usable on the phone; 10-minute background run completes |
| **v2.9.0 – 2D field complete in the app** | 5 Feb 2027 | 🟢 implemented 8 Dec | Geometry editor with F5 transient, F6 thermal, multi-shape conductors and boundary editor; B-H curve and axisymmetric F5/F6; Gmsh material mapping, heat flux density map, DXF import | Own geometry = template to 1e-6, toroid and saturation vs. closed forms, physics review passed |
| **v2.10.0 – Magnetics and lifetime** | 26 Feb 2027 | 🟢 implemented 8 Dec (PR #295) | Transformers with several windings, μ_r roll-off, Steinmetz(T), DC bias; buck inductor in mode 4; lifetime models LESIT/Bayerer | Reference cases vs. Dowell, leakage inductance, datasheet curves and Bayerer by hand, physics review passed |
| **v2.11.0 – Schematic and converter models** | 12 Mar 2027 | 🟢 implemented 8 Dec | Net highlighting, wires that follow moved parts, SPICE import of IGBT/STEP; sweep and optimizer unified; model limits for flyback CCM and resonant converters | Flyback power balance < 0.1 %, resonant switching current vs. exact circuit, physics review passed |
| **v2.12.0 – Local AI quality** | 26 Mar 2027 | 🟢 implemented 9 Dec; model evaluation 6 of 8 by majority over 3 seeds, 7/8 target missed, follow-up open | Local 7B model on 7 of 8 test prompts, structured warnings, compact tool set extended by the 2.0 tools | `jouleon assistant --eval` reaches 7/8 stably over several runs |
| **v2.13.0 – Parallel sweeps and surrogate models** | – | 🟢 implemented 10 Dec (#305); patch 2.13.1 (11 Dec): tabs can be switched off (default Project, Schematic, Plot), Windows release build fixed; patch 2.13.2: assistant shown only with a configured AI | Sweep points in parallel (bit-identical to serial); surrogate-assisted optimisation up to 6 parameters with an RBF model (default) or a Burn MLP ensemble, every candidate checked by the kernel; AI tool, MCP, CLI `--surrogate` and the optimizer page | Optimum within 1 % of the kernel minimiser with at most 10 % of a grid's kernel runs; only kernel values in results and reports |
| **v2.14.0 – Field probe, amplifiers, measurement chain, 3D view** | – | 🟢 implemented 10–12 Dec (#308); patch 2.14.1 (12 Dec): controlled sources and op-amp in the schematic editor, field probe in the field tab, measurement chain page | Field probe, controlled sources and ideal op-amp, capacitor loops in the transient solver, axisymmetric electrostatics, measurement-chain blocks (sensor, sinc converter), 3D view of 2D field results, computation time from the Rust core | Reference cases vs. closed forms, physics review passed |
| **v2.15.0 – Cloud assistant with the Claude subscription** | – | 🟢 implemented 13 Dec (#341); patch 2.15.1 (13 Dec): fixes and texts from a GUI review | Desktop: the cloud assistant can run on your Claude subscription through your own signed-in Claude Code instead of an API key | Settings switch API key / Claude subscription, Test connection, cancel ends the Claude Code process |
| **v2.16.0 – Onboarding from the GUI review** | – | 🟢 implemented 13 Dec | The start page offers the hidden pages and opens every example on its page; empty pages explain the next step; descriptive form labels; clickable user guide and first steps in the help; range checks at the fields; the plot page shows the newest run; tab switches in the settings; wired flyback and push-pull schematics | Widget tests for each change; flyback and push-pull schematics give the same circuits and losses as the templates |
| **v2.17.0 – Schematic editor and forms from the GUI review** | – | 🟢 implemented 13 Dec; patch 2.17.1 (14 Dec): readable device names in the results, part keys work without a click, A_e and V_e in mm² and mm³ | Undo and redo in the project form; losses before the solver details and one prefix per loss column; template tiles with Cancel in the "New" dialog; schematic palette with symbols and keys, part values in the drawing, missing connections shown quietly while drawing, File menu, context menu, strong selection colour, larger result area after a run, checked PWL input; field 2D zoomed to the conductors; lengths in mm; one input-field style; one axis per unit in the load profile | Widget tests for each change; no physics change |
| **v3.0.0 – Split into several repositories and Git support** | 12 Feb 2027 | 🟢 split into repositories done 19–20 Dec (#319–#325); Git support (#351–#357) built 20 Dec; release notes 3.0.0 ready 20 Dec; field test of the GitHub sign-in by Lukas still open (#357) | Jouleon in its own public GitHub organisation `jouleon`: `jouleon-core`, `jouleon-fem2d`, `jouleon-library`, `jouleon-io` (+ surrogate), `jouleon-ai` (+ llm), `jouleon-mcp`, `jouleon-python` and `jouleon-app` (Flutter + `jouleon-ffi`) as separate repositories and Cargo packages with their own SemVer versions (Git tags of the public repositories first, crates.io after the licence tasks); umbrella repository `jouleon` (today's repository, transferred) with the CLI, version pins, reference cases, roadmap and release pipeline; GitHub Project across the Jouleon repositories; go/no-go by Lukas after the lower layers. **Git support in the app:** projects and your own part library in a Git workspace, synced between desktop and Android through any Git host, merged by meaning instead of line by line; releases of projects and the library through tags with a version compare; team work through branches with history and pull requests; new building block `jouleon-vcs`. Plans: [multi-repo-strategy.md](https://github.com/jouleon/jouleon/blob/main/docs/roadmap/multi-repo-strategy.md), [git-in-the-app.md](https://github.com/jouleon/jouleon/blob/main/docs/roadmap/git-in-the-app.md) | Release v3.0.0 built from the pinned packages with a compatibility table, all reference cases green, same release packages as v2.14.x; two devices sync one project through a private GitHub repo |
| **v3.1.0 – L/C from model parameters in the assistant and the app** | 21 Dec 2026 | ✅ built 21 Dec, release notes 3.1.0 ready | Inductance and capacitance from model parameters (core with air gap, A_L value, wire, coax, microstrip, plate capacitor, DC-bias derating, ESR) and L/C_out of buck, boost, flyback, push-pull and full bridge for a given ripple, as assistant tools (also for the local model and Gemini Nano on Android) and as an L/C calculator next to the L and C fields of the app; assistant answers can be selected and copied | Tools callable from the assistant on desktop and Android; calculator result goes into the field |
| **v3.2.0 – Git support completed** | 22 Dec 2026 | ✅ built 22 Dec, release notes 3.2.0 ready | Safe pull (no data loss when a file is saved or the app is killed during a sync), released versions read-only in the project editor, results of two versions side by side, pull requests and releases created on GitHub from the app, background sync on Android (off by default), fix of an Android crash after very short calculations | A pull never overwrites or undoes a saved change; a released version can be calculated and compared without touching the project file |
| **v3.3.0 – Side tabs** | 29 Jan 2027 | 🟢 built 22 Dec, release notes 3.3.0 ready ([concept](https://github.com/jouleon/jouleon/blob/main/docs/roadmap/assistant-first-ui.md), #376–#379) | Conversation on the left, every page as a tab in a side panel on the right that opens by itself for new results; classic layout selectable | The examples can be opened, calculated and shown in both layouts |
| **v3.4.0 – Assistant as the main input** | 26 Feb 2027 | 🟢 built 22 Dec, release notes 3.4.0 ready, evaluation with a cloud model open (#380–#383) | The assistant operates the app: create a project, change values, calculate, open a view, plot, undo; change cards with old and new values; the same actions as commands without AI; saved conversations | Every action works by word, command and click and is undoable |
| **v3.5.0 – Assistant-first on phone and web, completion** | 19 Mar 2027 | 🟢 built 23 Dec, release notes 3.5.0 ready, field test open (#384–#386) | Conversation as start page on the phone with full-screen tabs; new interface in the web demo (commands, no AI); user guide; classic layout removed | Field test by Lukas: one real project from the first question to the PDF report |
| **v3.6.0 – Digital controller as a script** | 23 Dec 2026 | 🟢 built 23 Dec, release notes 3.6.0 ready | Closed control loop in own circuits: a script (PI and PID templates) measures and sets the duty cycles once per sampling period; editor in the app and the web demo; example with a controller in C over Python | The controlled buck holds 12 V through a load step |
| **v3.7.0 – Schematic and plot in the web demo** | 24 Dec 2026 | 🟢 built 24 Dec, release notes 3.7.0 ready | Schematic editor, own circuits and plot page in the browser; schematic and SPICE files by upload and download | The controlled buck shows its schematic and curves in the web demo |
| **v3.8.0 – Controller design** | 24 Dec 2026 | 🟢 built 24 Dec, release notes 3.8.0 ready | Gains of a PI or PID voltage controller for buck and boost with phase and gain margin; load steps judged in the simulation; language model in the web demo | Figures agree with an independent oracle and with the switched simulation |
| **v3.9.0 – Real switching edges** | 25 Dec 2026 | 🟢 built 25 Dec, release notes 3.9.0 ready | One switching edge of a run calculated again with real MOSFETs, double-pulse test, import of PLECS loss models, SiC MOSFETs G3R40MT12K and G3F25MT06K in the library; the same tools for the assistant, MCP and Python | Energies, slopes and peaks agree with ngspice |
| **v3.10.0 – Inductors, capacitors and real cores** | 25 Dec 2026 | 🟢 built 25 Dec, release notes 3.10.0 ready | Filter inductor of every converter that has one, losses of the output capacitor, materials and cores of Magnetics, full bridge with a large leakage inductance, full-bridge example with SiC MOSFETs of Navitas | Closed forms, independent oracles and the simulated circuits agree |
| **v3.10.1 – Shorter 2D field page and an outline for long pages** | 26 Dec 2026 | 🟢 built 26 Dec, release notes 3.10.1 ready | Closed rows for the many shapes of a winding on the 2D field page (it was very slow on a phone), outline to jump between the sections of a long page, inductor design into the loss balance with one click, corrected input fields of the 2D field page, GeckoCIRCUITS as a further simulator in the benchmark | App tests at phone size; copied inductor values agree with hand values; open: try-out on a real phone |
| **v3.11.0 – Import hand-drawn schematics** | 27 Dec 2026 | 🟢 built 27 Dec, release notes 3.11.0 ready ([plan](https://github.com/jouleon/jouleon/blob/main/docs/roadmap/hand-drawn-schematics.md)) | Photo of a circuit on paper → editable schematic: wires followed in plain Rust, parts tapped or read by Claude after consent, open questions next to the photo; the ten converter templates recognised in any schematic | A sketch becomes a running project without AI |
| **v3.11.1 – Security fixes and MCP package** | 27 Dec 2026 | 🟢 built 27 Dec, release notes 3.11.1 ready | Security fixes for Git workspaces, the file tools, cloud models, circuit runs and the MCP server; new circuits over MCP and an MCP package for Claude ([guide](MCP-Server)) | Each fix has tests of its own; results of the reference cases unchanged |
| **v3.12.0 – Conducted emissions** | 27 Dec 2026 | 🟢 built 27 Dec, release notes 3.12.0 ready | Page "EMC": disturbance voltage of a drawn converter from 150 kHz to 30 MHz with common and differential mode, limits, real switching edges and a measured curve; the same tool for the assistant, MCP and Python | A half bridge agrees with ngspice within 0.2 dB; open: comparison with a measured converter |
| **v3.13.0 – EMC filter design** | 28 Dec 2026 | 🟢 built 28 Dec, release notes 3.13.0 ready | Filter assistant on the page "EMC", frequency response, common-mode choke, losses of the filter, disturbance against switching losses, real edges for transformers and IGBTs; the same tools for the assistant, MCP and Python | The example half bridge comes below the limit in the calculation; full bridge with transformer and half bridge with IGBTs agree with ngspice |
| **v3.14.0 – EMC receiver, mains harmonics and stray field** | 28 Dec 2026 | 🟢 built 28 Dec, release notes 3.14.0 ready | Calculated receiver for sine PWM, PFC and rectifiers, spectrum and THD, power factor, mains harmonics next to IEC 61000-3-2 and -3-12, stray field from the 2D field | EMC work complete; open: comparison with a measured converter |
| **v3.15.0 – Radiated emission estimate** | 28 Dec 2026 | 🟢 built 28 Dec, release notes 3.15.0, 3.15.1 and 3.15.2 (bug fixes) ready | Allowed current of cables and loops at 1 m, 3 m and 10 m from 30 MHz to 300 MHz, field strength from a measured current or (3.15.1) one from the schematic, limits of UN R10, CISPR 11 and the FCC | Agrees with an own calculation within 0.1 dB and with NEC-2 within about 1 dB up to 150 MHz; open: comparison with a measurement |
| **v3.16.0 – Junction temperature over time and non-linear passives** | 28 Dec 2026 | 🟢 built 28 Dec, release notes 3.16.0, 3.16.1 (faster field solver and EMC analysis) and 3.16.2 (faster simulation of switched circuits) ready | T_j(t) of own circuits in a transient, the steady state and load profiles, own thermal networks in the schematic, saturating inductors, voltage-dependent capacitors | Agrees with independent calculations of two chips on one heat sink and of a phase leg of an inverter |
| **v3.17.0 – Control beyond the duty cycle and thyristors** | 29 Dec 2026 | 🟢 built 29 Dec, release notes 3.17.0 ready | Controllers for frequency, phase shift, switch states and comparators, thyristor with firing angle, Bode plot with impedances and loop gain of the simulated circuit; the same tools for the assistant, MCP and Python | Hysteresis buck, thyristor bridges and a switched buck agree with closed forms |
| **v3.17.1 – Missing switching losses and faster calculations** | 29 Dec 2026 | 🟢 built 29 Dec, release notes 3.17.1 ready | Turn-on and recovery losses that were missing in the resonant converters, push-pull, flyback and full bridge; faster simulation and optimiser | Analytic mode and simulation agree within 1.5 % for the example converters |
| **v3.17.2 – Turn-on energy matches the freewheeling device** | 30 Dec 2026 | 🟢 built 30 Dec, release notes 3.17.2 ready | Turn-on energy without the recovery of a body diode where the converter has a Schottky diode or a GaN HEMT | The loss table says where the recovery is counted, with a note where the datasheet does not say enough |
| **v3.17.3 – Faster circuit simulation** | 30 Dec 2026 | 🟢 built 30 Dec, release notes 3.17.3 ready | Faster simulation of switched circuits and large networks, no new functions | Same results as 3.17.2 |
| **v3.17.4 – Thermal networks on their own** | 31 Dec 2026 | 🟢 built 31 Dec, release notes 3.17.4 ready | Temperatures over time of a drawn thermal network without semiconductor or circuit; second pin for heat capacity and heat source | Agrees with the closed form of two heat capacities |
| **v3.17.5 – How a result was calculated** | 1 Jan 2027 | 🟢 built 1 Jan, release notes 3.17.5 ready | A book symbol next to each result explains the calculation; 57 articles in English and German, also about the solution methods | About half of the articles compared thoroughly with the source code |
| **v3.17.6 – Chat bubble and colour themes** | 2 Jan 2027 | 🟢 built 2 Jan, release notes 3.17.6 ready | On Android a movable bubble above the tabs opens conversation, help and articles; choice of the colour theme, with "Future" as the default | Widget tests; not yet tried on a real phone |
| **v3.17.7 – Resistor as heat source** | 2 Jan 2027 | 🟢 built 2 Jan, release notes 3.17.7 ready | The losses of a resistor heat the drawn thermal network, alone or together with semiconductors; optional temperature coefficient | Closed forms for DC, duty cycle, sine and heating |
| **v3.18.0 – Offline recognition of hand-drawn parts** | 26 Mar 2027 | 📅 planned | Own small detector for the parts, on desktop and Android | Targets of the plan met without a network connection |
| **v3.19.0 – Larger schematics** | – | 📅 planned | Global parameters, subcircuits, control blocks | See issues #428–#431 |
| **Electric drives (version open)** | – | 📅 planned | Motor operating point for the B6 inverter, electric machines as parts | See issues #432, #433 |
| **Windows signing and Microsoft Store** | – | ⏸️ on hold | Signed Windows packages (code-signing certificate or store signing), MSIX package, Microsoft Partner Center entry, store package from the release run | App published in the Microsoft Store, installer without SmartScreen warning |
| **v4.0.0 – Apple apps (macOS + iOS)** | – | ⏸️ on hold | macOS build (universal, signed, notarised, DMG) and CI jobs back on, llama.cpp on Apple (Metal); iOS: XCFramework, TestFlight, App Store review | Signed DMG, app in TestFlight or the App Store |

## Order and rules

- **Desktop first:** Windows and Linux → Android → 2D field extension → extensions (v2.x) →
  Apple (v4.0.0) last.
- **On hold:** v4.0.0 and *Windows signing and Microsoft Store* have no date. Only Lukas starts
  them; no agent starts them as "next phase" on its own.
- **Release tags** (`vX.Y.Z`) are set by Lukas; the release workflow then builds Windows, Linux,
  Android, web and Python packages. Release notes go to `docs/releases/<tag>.md` first.

## Assumptions behind the schedule

- **Development** runs in AI agent waves; Lukas reviews, tests and decides. Usage limits allow
  about 4–5 productive agent days per week.
- **CI budget:** few, larger pull requests; Windows jobs only on `main` or with the `ci:full`
  label; macOS and iOS jobs are off until v4.0.0.
- **Human bottlenecks** set the pace from the beta on: field tests, Play Store account and
  12 testers for 14 days, real-device tests, store reviews.
- **Holidays** 24 Dec 2026 – 6 Jan 2027 with low capacity; every date from v0.3.0 on has about
  30 % buffer. If a milestone slips, the following ones move; the order stays.
