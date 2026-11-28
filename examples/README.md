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
| [`python/sweep_f_sw.py`](python/sweep_f_sw.py) | sweep the switching frequency of a buck (`buck_losses`), CSV to stdout or `--out` |
| [`python/evaluate_project.py`](python/evaluate_project.py) | `.jouleon` file → loss table (`validate_project`, `evaluate_project`), `--json` for the raw result |
| [`python/claude_agent.py`](python/claude_agent.py) | Claude API tool-use loop with `jouleon.tools()`, tools run locally; `--dry-run` prints the tool list offline |
| [`python/test_examples.py`](python/test_examples.py) | pytest for the scripts above (no network) |

## Python examples

Need the `jouleon` package in the active environment (see
[crates/jouleon-py/README.md](../crates/jouleon-py/README.md)):

```bash
cd crates/jouleon-py && maturin develop --release && cd ../..
python examples/python/sweep_f_sw.py --f-sw 100e3 200e3 400e3
python examples/python/evaluate_project.py examples/claude-code/projects/b6-shared-heatsink.jouleon
python examples/python/claude_agent.py --dry-run
pytest examples/python
```

`claude_agent.py` without `--dry-run` sends the question, the tool list and every tool result
to the Anthropic API. That is opt-in: it needs `pip install anthropic` and an API key in the
environment variable `ANTHROPIC_API_KEY` (never put a key in a file of this repository). The
model only selects tools and arguments; failing tool calls go back to it as `tool_result` with
`is_error: true`. The script requests the server-side refusal fallback (`fallbacks: "default"`);
pass `--no-fallbacks` for a model or platform without it.

Sample output of the sweep (default operating point = reference case
`topology/buck-48v-12v-20a-si`; the 200 kHz row equals that case's expected values):

```text
f_sw_hz,duty,high_side_conduction_w,high_side_switching_w,high_side_t_j_c,low_side_conduction_w,low_side_switching_w,low_side_t_j_c,total_w,efficiency_switches_only
100000.0,0.25,0.4732271735148142,3.7632000000000003,50.59106793360732,1.3590552949481514,0.0,43.397638223558545,5.595482468462967,0.9772166718531499
200000.0,0.25,0.49984432262494605,7.526400000000001,60.06561080622187,1.3590552949481514,0.0,43.397638223558545,9.385299617573098,0.9623662676510393
400000.0,0.25,0.5530786208452096,15.052800000000001,79.01469655145098,1.3590552949481514,0.0,43.397638223558545,16.964933915793363,0.9339795759006062
```
