# Jouleon examples with Claude Code

This folder is a Claude Code workspace for the Jouleon MCP server (see `README.md`).

- Take every number (losses in W, temperatures in °C, thermal resistances in K/W, R' in Ω/m,
  L' in H/m) from a Jouleon tool or resource. Do not calculate, estimate, interpolate or derive
  ratios yourself; if a value is needed that no tool returns, say so.
- Tool arguments are SI units (V, A, Hz, K/W, m, S/m), temperatures in °C.
- Use only library parts that `list_components` returns (`example-*` parts).
- Do not edit the files in `projects/`; change a copy of the project JSON in the tool argument.
