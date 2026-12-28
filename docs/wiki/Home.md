<p align="center"><img src="https://raw.githubusercontent.com/jouleon/jouleon/main/assets/logo.svg" width="128" alt="Jouleon logo"></p>

# Jouleon

**Electro-thermal loss simulation for power electronics, with a 2D field solver.**

Jouleon calculates the losses and temperatures of power electronic converters: conduction,
switching and reverse-recovery losses of every semiconductor, core and winding losses of
inductors and transformers, junction and heat-sink temperatures, and 2D finite-element field
solutions for conductors, windings and PCB cross-sections. It runs locally on Windows, Linux and
Android, with a browser demo, a local AI assistant and an MCP server for AI agents. Projects and
your own part library can sync between devices and teams through Git ([Git support](Git-Support)).
Claude and other AI clients can create circuits and calculate with Jouleon
([Jouleon in Claude](MCP-Server)).

## Try it in the browser

**[Open the web demo](https://jouleon.github.io/jouleon/)**: Jouleon's calculation core runs as
WebAssembly directly in your browser. Nothing is installed and your data is sent nowhere; every
number is calculated on your own computer.

- Pick a converter template ("New…") or open your own `.jouleon` project, change the
  operating point and press *Calculate*: you get the loss balance of every component, junction
  and heat-sink temperatures and the efficiency.
- Or type it: `f_sw 400k` changes the switching frequency and calculates, `/show report` opens the
  report.
- Draw your own circuit in the schematic editor or open a SPICE netlist, simulate it and look at
  the curves in the plot. The example "Controlled buck 48 V → 12 V with a load step" shows both.
- Run a parameter sweep (e.g. efficiency over load current), save the project as a download and
  export the PDF report.
- Ask the assistant: press "Load model", and a small language model runs in your browser. It is
  downloaded once (1.4 GB, from Hugging Face) and needs WebGPU; commands work without it.
- The 2D field page, magnetics designer, load profiles, optimizer and the cloud assistant need
  the [desktop or Android app](https://github.com/jouleon/jouleon/releases), the MCP server the
  desktop app.
- A recent Chrome, Edge or Firefox is needed (threaded WebAssembly). The demo always shows the
  latest release.

**[Benchmark report](https://jouleon.github.io/jouleon/benchmark/)**: every release runs the
cross-simulator benchmark and publishes its report next to the demo (also linked from the
demo's banner). It compares Jouleon's transient kernel with ngspice, OpenModelica,
Julia/ModelingToolkit and (since v3.10.1) GeckoCIRCUITS on the same circuits: expected vs. simulated values, every time signal as
an interactive chart (each simulator can be shown or hidden) and the run times. Method and cases:
[`benchmarks/xsim`](https://github.com/jouleon/jouleon/blob/main/benchmarks/xsim/README.md).
The report exists from the first release after v2.12.0 on.

## Pages

| Page | Content |
|------|---------|
| [Application overview](Application-Overview) | What Jouleon does, the app pages, simulation modes, architecture and interfaces |
| [Jouleon in Claude (MCP server)](MCP-Server) | Connect Jouleon to Claude Desktop, Claude Code or another AI client step by step, first circuit, tools, security, troubleshooting |
| [Git support](Git-Support) | Sync projects and your own part library between devices through Git, released versions, team library, branches |
| [Milestone plan](Milestone-Plan) | All milestones from v0.1.0-alpha to v4.0.0 with dates, content and status |

## The name

**Jouleon** = **Joule** (the Joule effect, P = I²·R: every loss ends up as Joule heat) +
**EON**, an acronym with four readings:

| EON reading | Meaning |
|-------------|---------|
| **E**lectro-thermal **O**perating **N**etwork | The coupled electrical and thermal network that is simulated |
| **E**lectrical **O**ptimization and **N**umerical thermal analysis | Design optimization combined with numerical thermal analysis |
| **E**lectro-thermal **O**rchestrated **N**umerics | Electrical and thermal solvers that run together |
| **E**nergy **O**f **N**ets | The energy lost in circuit networks |

## Further documentation in the repository

- [User guide](https://github.com/jouleon/jouleon-app/blob/main/docs/user/README.md) (English)
- [Roadmap and schedule](https://github.com/jouleon/jouleon/blob/main/docs/roadmap.md) (source of the milestone plan)
- [Implementation strategy](https://github.com/jouleon/jouleon/blob/main/docs/strategy.md)
- [Build instructions](https://github.com/jouleon/jouleon/blob/main/docs/development.md)
- [Repositories of the organisation jouleon](https://github.com/jouleon) (building blocks, app, umbrella; overview in the [application overview](Application-Overview))
- [Releases](https://github.com/jouleon/jouleon/releases) and [GitHub milestones](https://github.com/jouleon/jouleon/milestones)

## License

Jouleon is dual-licensed: GNU AGPL v3 or later, or a commercial licence for closed-source use
(see [LICENSING.md](https://github.com/jouleon/jouleon/blob/main/LICENSING.md)). Contributions
need the [CLA](https://github.com/jouleon/jouleon/blob/main/CLA.md).

---
*The wiki pages are generated from `docs/wiki/` in the repository. Edit them there, not in the wiki.*
