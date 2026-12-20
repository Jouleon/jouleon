# Examples

Ways to use Jouleon from outside the app. Every example calls the Jouleon tools
(`jouleon_ai::tools`, the same definitions as the built-in assistant and the MCP server); none
computes losses, temperatures or fields itself. Units are SI (V, A, W, Hz, K/W, m, S/m),
temperatures in °C. Only generic `example-*` parts are used.

| Folder / file | What |
| --- | --- |
| [`claude-code/`](claude-code/README.md) | Claude Code workspace: `.mcp.json` (stdio with `--project-dir`), `.mcp.http.json` (Streamable HTTP), example projects |
| [`claude-code/01-loss-balance-buck.md`](claude-code/01-loss-balance-buck.md) | loss balance of a buck project (`loss_balance` prompt, `evaluate_project`), checked against `topology/buck-48v-12v-20a-si` |
| [`claude-code/02-heatsink-sizing-b6.md`](claude-code/02-heatsink-sizing-b6.md) | heat-sink sizing for a B6 inverter (`size_heatsink` prompt), checked against `topology/b6-shared-heatsink` |
| [`claude-code/03-round-wire-rac.md`](claude-code/03-round-wire-rac.md) | R_ac and L' of a round wire (`field2d_extract_rl`), checked against `field2d/round-wire-skin` |

## Python examples

The Python scripts (frequency sweep, project loss table, Claude API tool-use loop) live with the
bindings in [jouleon-python/examples](https://github.com/jouleon/jouleon-python/tree/main/examples)
since the multi-repo split (R4, #323).
