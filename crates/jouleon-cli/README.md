# jouleon-cli

Command line of Jouleon (binary `jouleon`): batch runs of the converter topologies, transient and field runs, `jouleon check` for the reference cases, the assistant and the MCP server.

This crate belongs to the umbrella repository: its tests run the reference cases in `tests/reference` and check the example projects in `examples/projects`.

## Licence

AGPL-3.0-or-later, with a commercial licence available; see
[LICENSING.md](https://github.com/jouleon/jouleon/blob/main/LICENSING.md).

Part of [Jouleon](https://github.com/jouleon/jouleon), electro-thermal loss simulation for power
electronics. Units are SI throughout (V, A, W, Ω, H, F, J, s, Hz, K/W); temperatures are in °C at
the API, temperature differences in K.
