# Jouleon with Claude Code

Claude Code talks to Jouleon through the MCP server `jouleon mcp`. The model chooses tools and
arguments; every number comes from a Jouleon tool (`jouleon_ai::tools`). Nothing in this folder
computes physics.

| File | Content |
| --- | --- |
| `.mcp.json` | project MCP config, stdio: starts `jouleon mcp --project-dir projects` |
| `.mcp.http.json` | the same server over Streamable HTTP on `127.0.0.1` |
| `CLAUDE.md` | instructions for Claude in this folder (numbers only from tools, SI units) |
| `projects/buck-48v-12v-20a.jouleon` | synchronous buck, two `example-si-100v`, per-device thermal paths (reference case `topology/buck-48v-12v-20a-si`) |
| `projects/b6-shared-heatsink.jouleon` | B6 inverter, 6 × `example-igbt-1200v` IGBT + diode on one heat sink (reference case `topology/b6-shared-heatsink`) |
| [`01-loss-balance-buck.md`](01-loss-balance-buck.md) | walkthrough: loss balance of the buck project (`loss_balance` prompt, `evaluate_project`) |
| [`02-heatsink-sizing-b6.md`](02-heatsink-sizing-b6.md) | walkthrough: heat-sink sizing for the B6 (`size_heatsink` prompt) |
| [`03-round-wire-rac.md`](03-round-wire-rac.md) | walkthrough: R_ac of a round wire (`field2d_extract_rl`) |

The project files are copies of the `jouleon-io` test fixtures (format version 3) and use only
generic `example-*` parts, no real datasheet values.

## Setup

Setup without this folder, for Claude Desktop and for the ready-made program:
[Jouleon in Claude](https://github.com/jouleon/jouleon/wiki/MCP-Server).

1. Download the program `jouleon` from a [release](https://github.com/jouleon/jouleon/releases) (from v3.12.0
   on) and set `JOULEON_BIN` to its path, or build it (rustc ≥ 1.95):

   ```bash
   cargo install --path crates/jouleon-cli        # puts jouleon into ~/.cargo/bin
   # or: cargo build --release -p jouleon-cli && export JOULEON_BIN="$PWD/target/release/jouleon"
   ```

2. Start Claude Code in this folder, so that `.mcp.json` and `CLAUDE.md` apply:

   ```bash
   cd examples/claude-code
   claude
   ```

   Claude Code asks once to approve the project server `jouleon`. Check it with `/mcp` (or
   `claude mcp list`): `jouleon … ✓ Connected`.

### Variables in `.mcp.json`

Claude Code expands `${VAR:-default}` in `.mcp.json`:

| Variable | Default | Meaning |
| --- | --- | --- |
| `JOULEON_BIN` | `jouleon` (from `PATH`) | path of the `jouleon` binary |
| `JOULEON_PROJECT_DIR` | `projects` | directory whose `*.jouleon` files become resources; relative paths resolve against the folder Claude Code starts in. Set an absolute path if Claude Code is started elsewhere |

`jouleon mcp` exits with code 2 if the project directory does not exist; `/mcp` then shows the
server as failed.

### HTTP variant

Start the server once in a terminal (it keeps running and serves several clients), then point
Claude Code at the HTTP config instead of `.mcp.json`:

```bash
export JOULEON_MCP_TOKEN=$(openssl rand -hex 32)
jouleon mcp --http --project-dir "$PWD/projects"            # http://127.0.0.1:8765/mcp
claude --strict-mcp-config --mcp-config .mcp.http.json      # same shell: sends the token
```

`JOULEON_MCP_PORT` changes the port in `.mcp.http.json` (start the server with the same
`--port`). The server binds `127.0.0.1` and refuses requests without the bearer token from
`JOULEON_MCP_TOKEN` (`.mcp.http.json` sends it as `Authorization` header); do not use
`--bind 0.0.0.0` on a shared network. Details: [jouleon-mcp README](https://github.com/jouleon/jouleon-mcp#readme).

## What Claude sees

- **Tools**: all Jouleon tools (`list_components`, `buck_losses`, `b6_thermal`, `magnetics_losses`,
  `evaluate_project`, `schematic_create`, `field2d_extract_rl`, …). Each description states the units.
- **Resources**: `jouleon://component/{id}`, and for each project file
  `jouleon://project/{name}` and `jouleon://project/{name}/result`. In Claude Code, type `@`
  to attach a resource.
- **Prompts**: `loss_balance`, `size_heatsink`, `compare_parts`, `new_circuit`. In Claude Code they are slash
  commands: `/mcp__jouleon__loss_balance buck-48v-12v-20a`.

## Checking the numbers

Every walkthrough names a reference case in [`tests/reference`](../../tests/reference). Its
`case.json` holds the independently derived expected values (closed form or oracle script, see
the case's `README.md`). Run the case against the same tool the model called (commands in the
walkthroughs run from the repository root):

```bash
jouleon check tests/reference/topology/buck-48v-12v-20a-si      # PASS  topology/buck-48v-12v-20a-si
```

and compare the values the model reported with `expected` in `case.json`. The Python scripts
in [jouleon-python/examples](https://github.com/jouleon/jouleon-python/tree/main/examples) reproduce the tool results without Claude.
