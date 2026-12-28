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
| **Let Claude calculate with Jouleon (MCP)** | [Step-by-step guide](https://github.com/jouleon/jouleon/wiki/MCP-Server) |
| **Install the desktop or Android app** | [Releases](https://github.com/jouleon/jouleon/releases) and the [user guide](https://github.com/jouleon/jouleon-app/blob/main/docs/user/README.md) |

### Web demo

The [web demo](https://jouleon.github.io/jouleon/) runs Jouleon's calculation core as
WebAssembly directly in your browser. Nothing is installed and your data is not sent to a server:
every number is calculated on your own computer. Pick a converter template, change the
operating point and press *Calculate* to get the losses of every component, the junction and
heat-sink temperatures and the efficiency. You can also draw your own circuit in the schematic
editor, look at its curves in the plot, run a parameter sweep and export a PDF report. The
assistant answers free questions with a small language model that runs in the browser too; the
browser downloads it (1.4 GB, from Hugging Face) only when you ask for it. The 2D
field solver, the magnetics designer and the optimizer need the desktop or Android app. Use a recent Chrome, Edge or Firefox. The demo always shows the latest release.

### Get-started video

[![Get started with Jouleon: a boost converter from 400 V to 850 V, 10 kW, from the first number to the report](https://raw.githubusercontent.com/jouleon/.github/main/profile/jouleon-get-started.jpg)](https://github.com/jouleon/.github/blob/main/profile/jouleon-get-started.mp4)

The [video](https://github.com/jouleon/.github/blob/main/profile/jouleon-get-started.mp4)
(MP4, 20 MB, with sound and English and German subtitles) designs a boost converter from 400 V to
850 V with the desktop app: losses, output capacitor, plot, a real switching edge, parameter
sweep, load profile, inductor with a real core, PDF report, schematic editor, a digital controller
and the 2D field of the inductor. Recorded with Jouleon 3.10.0.

### Jouleon in Claude (MCP)

Jouleon has a server for the [Model Context Protocol](https://modelcontextprotocol.io) (MCP). Connect it to
Claude Desktop, Claude Code or another MCP client, and describe what you need:

> Design a SEPIC converter from 24 V to 12 V, 2 A, 200 kHz with Jouleon. Simulate it and save the schematic.

Claude creates the circuit, simulates it and gives you a schematic that opens in the Jouleon app. It can also
calculate the losses and temperatures of your projects, compare parts, size heat sinks and design inductors.
Every number comes from Jouleon's solvers, calculated on your computer; the AI never calculates itself.

- **Claude Desktop on Windows:** install the MCP package `jouleon-mcp-<version>.mcpb`, one file without a terminal.
- **Claude Code and other clients:** download the program `jouleon` for Windows or Linux and register it:
  `claude mcp add --scope user jouleon -- /full/path/to/jouleon mcp`
- **With the app open:** switch on the MCP server in the app's settings; Claude then sees the open project.

The package and the program are part of every [release](https://github.com/jouleon/jouleon/releases) from
v3.11.1 on. The [step-by-step guide](https://github.com/jouleon/jouleon/wiki/MCP-Server) shows each way, a first
circuit and what to do if something does not work.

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
  other tools can create circuits, run simulations and read results
  ([guide](https://github.com/jouleon/jouleon/wiki/MCP-Server)).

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
