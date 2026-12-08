<p align="center"><img src="https://raw.githubusercontent.com/lki1354/jouleon/main/assets/logo.svg" width="128" alt="Jouleon logo"></p>

# Jouleon

**Electro-thermal loss simulation for power electronics, with a 2D field solver.**

Jouleon calculates the losses and temperatures of power electronic converters: conduction,
switching and reverse-recovery losses of every semiconductor, core and winding losses of
inductors and transformers, junction and heat-sink temperatures, and 2D finite-element field
solutions for conductors, windings and PCB cross-sections. It runs locally on Windows, Linux and
Android, with a browser demo, a local AI assistant and an MCP server for AI agents.

## Pages

| Page | Content |
|------|---------|
| [Application overview](Application-Overview) | What Jouleon does, the app pages, simulation modes, architecture and interfaces |
| [Milestone plan](Milestone-Plan) | All milestones from v0.1.0-alpha to v3.0.0 with dates, content and status |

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

- [User guide](https://github.com/lki1354/jouleon/blob/main/docs/user/README.md) (English)
- [Roadmap and schedule](https://github.com/lki1354/jouleon/blob/main/docs/roadmap.md) (German, source of the milestone plan)
- [Implementation strategy](https://github.com/lki1354/jouleon/blob/main/docs/strategy.md) (German)
- [Build instructions](https://github.com/lki1354/jouleon/blob/main/docs/development.md) (German)
- [Releases](https://github.com/lki1354/jouleon/releases) and [GitHub milestones](https://github.com/lki1354/jouleon/milestones)

## License

Jouleon is dual-licensed: GNU AGPL v3 or later, or a commercial licence for closed-source use
(see [LICENSING.md](https://github.com/lki1354/jouleon/blob/main/LICENSING.md)). Contributions
need the [CLA](https://github.com/lki1354/jouleon/blob/main/CLA.md).

---
*The wiki pages are generated from `docs/wiki/` in the repository. Edit them there, not in the wiki.*
