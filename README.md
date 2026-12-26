<p align="center"><img src="assets/logo.svg" width="128" alt="Jouleon logo"></p>

# Jouleon

**Jouleon – electro-thermal loss simulation for power electronics**

Jouleon is an electro-thermal simulation tool for power electronics. Its focus is the
calculation of power losses (Verlustleistung) in semiconductors and passive components
and the resulting thermal behaviour of the system.

## Start here

New to Jouleon? Pick the link that matches what you want to do:

| I want to … | Go to |
|-------------|-------|
| **Try Jouleon right now, without installing anything** | [Web demo](https://jouleon.github.io/jouleon/) |
| **Watch how to use it, step by step** | [Get-started video](https://github.com/jouleon/.github/blob/main/profile/jouleon-get-started.mp4) (9 minutes, English) |
| **Understand what Jouleon does and how it works** | [Wiki](https://github.com/jouleon/jouleon/wiki) |
| **See how accurate and fast the solver is** | [Benchmark report](https://jouleon.github.io/jouleon/benchmark/) |
| **See what is done and what comes next** | [Roadmap](docs/roadmap.md) |
| **Install the desktop or Android app** | [Releases](https://github.com/jouleon/jouleon/releases) and the [user guide](https://github.com/jouleon/jouleon-app/blob/main/docs/user/README.md) |

### Web demo

The [web demo](https://jouleon.github.io/jouleon/) runs Jouleon's calculation core as
WebAssembly directly in your browser. Nothing is installed and nothing is sent to a server:
every number is calculated on your own computer. Pick a converter template, change the
operating point and press *Calculate* to get the losses of every component, the junction and
heat-sink temperatures and the efficiency. You can also draw your own circuit in the schematic
editor, look at its curves in the plot, run a parameter sweep and export a PDF report. The 2D
field solver, the magnetics designer, the optimizer and the AI assistant need the desktop or
Android app. Use a recent Chrome, Edge or Firefox. The demo always shows the latest release.

### Get-started video

[![Get started with Jouleon: a boost converter from 400 V to 850 V, 10 kW, from the first number to the report](https://raw.githubusercontent.com/jouleon/.github/main/profile/jouleon-get-started.jpg)](https://github.com/jouleon/.github/blob/main/profile/jouleon-get-started.mp4)

The [video](https://github.com/jouleon/.github/blob/main/profile/jouleon-get-started.mp4)
(MP4, 20 MB, with sound and English and German subtitles) designs a boost converter from 400 V to
850 V with the desktop app: losses, output capacitor, plot, a real switching edge, parameter
sweep, load profile, inductor with a real core, PDF report, schematic editor, a digital controller
and the 2D field of the inductor. Recorded with Jouleon 3.10.0.

### Wiki

The [wiki](https://github.com/jouleon/jouleon/wiki) is the best place to get an overview.
It explains in plain words what Jouleon calculates, walks through the pages of the app and the
simulation modes, and shows the architecture and the interfaces (CLI, Python, MCP). It also has
the full milestone plan with dates.

### Benchmark

Can you trust the numbers? The [benchmark report](https://jouleon.github.io/jouleon/benchmark/)
answers this. With every release, Jouleon's transient solver runs the same test circuits as four
established simulators: ngspice, OpenModelica, Julia/ModelingToolkit and GeckoCIRCUITS. The report shows the
expected and the simulated values side by side, every signal as an interactive chart (you can
show or hide each simulator) and the run times. The method and the test cases are described in
[benchmarks/xsim](benchmarks/xsim/README.md).

### Roadmap

The [roadmap](docs/roadmap.md) lists every milestone from the first alpha to the Apple apps,
with dates, content and status. The same milestones are on GitHub as
[milestones](https://github.com/jouleon/jouleon/milestones), so you can see the open issues of
each one.

## The name

**Jouleon** combines two parts:

- **Joule**: after the Joule effect, the heating of a conductor by electric current,
  P = I²·R, Heat / Energy: Q = I² R t (or E = I² R t). Every loss that Jouleon computes ends up as Joule heat.
- **EON**: an acronym with four readings, each describing one side of the tool:

| # | EON reading | Meaning |
|---|-------------|---------|
| 1 | **E**lectro-thermal **O**perating **N**etwork | The coupled electrical and thermal network that is simulated |
| 2 | **E**lectrical **O**ptimization and **N**umerical thermal analysis | Design optimization combined with numerical thermal analysis |
| 3 | **E**lectro-thermal **O**rchestrated **N**umerics | Electrical and thermal solvers that run together |
| 4 | **E**nergy **O**f **N**ets | The energy lost in circuit networks |

## Vision

- **Runs everywhere:** one tool for Windows and Linux on the desktop first, then
  Android, and macOS and iOS once the desktop application is finished.
- **Local first:** simulations, models and data stay on your device. No cloud
  account is needed to calculate losses.
- **2D field simulation:** finite-element solver for the magnetic field of coils and
  conductors (inductance, skin and proximity effect, eddy currents, AC resistance) and for
  capacitances on PCBs and between conductors. Results feed the loss and thermal models.
- **AI features:** an assistant helps to set up circuits, choose components and
  interpret loss and temperature results. It runs a local model by default (cloud only as
  opt-in) and takes every number from Jouleon's own tools, see
  [docs/assistant/README.md](docs/assistant/README.md).
- **MCP interface:** Jouleon exposes its models and solvers through the
  [Model Context Protocol](https://modelcontextprotocol.io), so AI agents and
  other tools can run simulations and read results.

The implementation strategy (Rust core, Flutter app, architecture and roadmap) is in
[docs/strategy.md](docs/strategy.md). Build instructions are in
[docs/development.md](docs/development.md).
Coding agents (multi-agent workflow, roles, verification) start at [AGENTS.md](AGENTS.md).

## Status

Jouleon is in active development. The desktop app for Windows and
Linux and the Android app are usable; see the [roadmap](docs/roadmap.md) for what comes next and
the [releases](https://github.com/jouleon/jouleon/releases) for downloads.

## License

Jouleon is dual-licensed: [GNU AGPL v3 or later](LICENSE) (with an additional permission for
Google's ML Kit on Android) or a commercial licence for closed-source use. Details in
[LICENSING.md](LICENSING.md). The name and logo are not covered by these licences, see
[TRADEMARKS.md](TRADEMARKS.md). Contributions need the [CLA](CLA.md), see
[CONTRIBUTING.md](CONTRIBUTING.md).
