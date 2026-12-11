<p align="center"><img src="assets/logo.svg" width="128" alt="Jouleon logo"></p>

# Jouleon

**Jouleon – electro-thermal loss simulation for power electronics**

Jouleon is an electro-thermal simulation tool for power electronics. Its focus is the
calculation of power losses (Verlustleistung) in semiconductors and passive components
and the resulting thermal behaviour of the system.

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
[docs/strategy.md](docs/strategy.md) (German). Build instructions are in
[docs/development.md](docs/development.md).
Coding agents (multi-agent workflow, roles, verification) start at [AGENTS.md](AGENTS.md).

## Status

Early development. More to follow.

## License

Jouleon is dual-licensed: [GNU AGPL v3 or later](LICENSE) (with an additional permission for
Google's ML Kit on Android) or a commercial licence for closed-source use. Details in
[LICENSING.md](LICENSING.md). The name and logo are not covered by these licences, see
[TRADEMARKS.md](TRADEMARKS.md). Contributions need the [CLA](CLA.md), see
[CONTRIBUTING.md](CONTRIBUTING.md).
