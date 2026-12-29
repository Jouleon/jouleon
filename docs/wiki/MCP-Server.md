# Jouleon in Claude (MCP server)

Jouleon has an **MCP server**. MCP (Model Context Protocol) is the standard way to give an AI client
such as Claude new tools. Once Jouleon is connected, you describe in a conversation what you need, and
Claude calculates it with Jouleon instead of estimating it:

- "Design a SEPIC converter from 24 V to 12 V, 2 A. Simulate it and give me the schematic."
- "Which losses does my buck project have, and how large may the heat sink's thermal resistance be?"
- "Compare these two MOSFETs in a half bridge at 400 V and 20 A."

Every number comes from Jouleon's own solvers, the same ones the app uses. The server runs on your
computer. It sends nothing to the internet; Claude itself sees what it asks for and what comes back.

**Contents:** [Which way fits me?](#which-way-fits-me) ·
[Claude Desktop](#claude-desktop-step-by-step) · [Claude Code](#claude-code-step-by-step) ·
[With the open Jouleon app](#with-the-open-jouleon-app) · [First circuit](#your-first-circuit) ·
[What Claude can use](#what-claude-can-use) · [Other clients](#other-mcp-clients) ·
[Security](#security) · [If it does not work](#if-it-does-not-work)

## Which way fits me?

| You use | Take | You need |
|---------|------|----------|
| Claude Desktop on Windows | [the MCP package `jouleon-mcp-<version>.mcpb`](#claude-desktop-step-by-step) | one file, no terminal |
| Claude Code (Windows, Linux) | [the program `jouleon`](#claude-code-step-by-step) | one file, one command |
| Claude Code together with the open Jouleon app | [the server in the app](#with-the-open-jouleon-app) | the Jouleon desktop app |

The MCP package and the program are part of every release **from v3.11.1 on**, on the
[releases page](https://github.com/jouleon/jouleon/releases). They are independent of the Jouleon app; you
do not have to install it. Before v3.11.1 only the server in the app exists ready to use.

There is no package for macOS yet (it comes with the Mac app, v4.0.0). With Rust installed you can build the
program yourself, see [Claude Code](#claude-code-step-by-step); this is not tested on macOS.

Claude in the browser and on the phone cannot reach the server, because it runs on your computer.

## Claude Desktop, step by step

1. Open the [latest release](https://github.com/jouleon/jouleon/releases/latest) and download
   `jouleon-mcp-<version>.mcpb`.
2. In Claude Desktop open **Settings → Extensions**. In newer versions the page is under
   **Settings → Desktop app → Extensions → Manage**.
3. Drag the file onto that page. If that does not work, use **Advanced settings → Install Extension…** and
   select the file.
4. Check the preview, select **Install** and confirm. A warning that the extension does not come from
   Anthropic's directory is expected; it comes from this project.
5. Choose the **project folder**: the folder with your `.jouleon` files. Claude can read the project files
   directly in this folder. If you have none yet, keep the suggestion (your documents folder).
6. Start a new conversation and ask: *"Which parts does the Jouleon library have?"* Claude asks for
   permission the first time it uses a tool. If a list of parts comes back, everything works.

For a new version, install the new file the same way.

## Claude Code, step by step

1. Download the program from the [latest release](https://github.com/jouleon/jouleon/releases/latest):
   `jouleon-cli-<version>-windows-x64.zip` or `jouleon-cli-<version>-linux-x64.tar.gz`.
2. Unpack it into a folder where it can stay. It is a single program without an installer.
3. Tell Claude Code where it is. Run this in a terminal, not inside a Claude Code session, with your own
   path:

   ```powershell
   # Windows (PowerShell)
   claude mcp add --scope user jouleon -- "C:\Tools\jouleon\jouleon.exe" mcp
   ```

   ```bash
   # Linux
   claude mcp add --scope user jouleon -- "$HOME/tools/jouleon/jouleon" mcp
   ```

   `--scope user` makes it available in all your folders. Everything after `--` is the command that starts
   the server.
4. Check the connection: `claude mcp list` shows `jouleon` as `Connected`.
5. Start `claude` and ask: *"Which parts does the Jouleon library have?"*

To let Claude read your project files, add the folder with an absolute path at the end:

```bash
claude mcp remove jouleon --scope user
claude mcp add --scope user jouleon -- "$HOME/tools/jouleon/jouleon" mcp --project-dir "$HOME/jouleon-projects"
```

You have Rust installed? Then `cargo install --git https://github.com/jouleon/jouleon jouleon-cli` builds the
same program, and the command is `jouleon mcp`.

A ready-made folder with example projects and walkthroughs is in
[examples/claude-code](https://github.com/jouleon/jouleon/tree/main/examples/claude-code).

## With the open Jouleon app

This way Claude sees the project that is open in the app, with every change you make.

1. In Jouleon open **Settings** and switch on **Enable MCP server**.
2. Press **Copy command**. The command contains the address and your access token:

   ```bash
   claude mcp add --transport http jouleon http://127.0.0.1:8765/mcp --header "Authorization: Bearer <token>"
   ```

3. Run it in a terminal and check it with `claude mcp list`.
4. Ask Claude Code: *"Make a loss balance of the project that is open in Jouleon."*

The server runs as long as the app is open. Claude can read the project but not change it.

## Your first circuit

Yes, Claude can create and simulate **new** circuits, not only the ten converter templates. Ask for example:

> Design a SEPIC converter from 24 V to 12 V, 2 A, 200 kHz with Jouleon. Simulate it, tell me the output
> voltage, its ripple and the peak switch current, and save the schematic.

What happens:

1. Claude writes the circuit as a netlist and simulates it with `transient_simulate`. It changes the values
   until the result fits.
2. `schematic_create` places and wires the parts and adds measuring points.
3. `schematic_simulate` runs the finished schematic once more.
4. Claude saves it as `sepic.jsch.json` (Claude Code) or shows you the file content to save.
5. In Jouleon you open the file in the schematic editor. "Use as project" there makes it a project.

In Claude Code the ready-made request for this is the command `/mcp__jouleon__new_circuit`. Other clients list
it as the prompt `new_circuit`.

Good to know:

- Switches and diodes are simulated with their on-state values. **Switching losses are not included** in
  this simulation; `switching_edge`, `double_pulse_test` and the loss tools of the templates calculate them, and for a
  project of your own circuit with parts from the library `circuit_losses`.
- Resistors, capacitors, inductors, sources, switches, MOSFETs, IGBTs, diodes, thyristors and transformers are placed
  automatically. Controlled sources and operational amplifiers can be simulated, but you draw them yourself.
- Claude chooses the values you do not give. Ask it to list them.
- With a picture of a drawn circuit in the conversation, Claude can use `propose_schematic`. Compare the
  result with the drawing.

## What Claude can use

**Tools** (all values in SI units, temperatures in °C):

| For | Tools |
|-----|-------|
| New circuits | `transient_simulate`, `schematic_create`, `schematic_simulate`, `schematic_to_netlist`, `propose_schematic` |
| Converter losses | `buck_losses`, `boost_losses`, `half_bridge_losses`, `b6_losses`, `full_bridge_losses`, `dab_losses`, `flyback_losses`, `push_pull_losses`, `cllc_losses`, `bidirectional_cll_losses`, `periodic_steady_state` |
| Your projects | `validate_project`, `evaluate_project`, `optimize_design`, `load_profile_simulate`, `circuit_losses`, `circuit_frequency_response`, `workspace_changes_since_tag` |
| Parts and switching | `list_components`, `get_component`, `import_plecs_model`, `propose_component`, `double_pulse_test`, `switching_edge` |
| Inductors, transformers, filters | `magnetics_design`, `magnetics_losses`, `transformer_design`, `converter_filter_design`, `lc_from_parameters`, `nonlinear_characteristic` |
| Conducted emission (EMC) and its filter | `conducted_emission`, `emc_filter_design`, `emc_filter_response`, `emc_trade_off` |
| Estimate of the radiated emission | `radiated_emission` |
| Harmonics, THD, power factor, mains harmonics | `signal_analysis` |
| Control | `controller_design`; `schematic_simulate` with a controller; Bode plot and margins: `circuit_frequency_response` |
| Heat and lifetime | `thermal_impedance`, `thermal_step_response`, `foster_to_cauer`, `shared_heatsink_temperatures`, `buck_thermal`, `b6_thermal`, `simulate_mission`, `rainflow`, `lifetime_estimate` |
| 2D field | `field2d_extract_rl`, `field2d_capacitance`, `field2d_current_flow`, `field2d_field_map`, `field2d_rac_sweep`, `field2d_convergence`, `field2d_stray_field`, `field2d_thermal`, `field2d_transient` |
| Measurement | `measurement_chain` |

**Prompts** are ready-made requests. In Claude Code they are commands such as `/mcp__jouleon__loss_balance`:

| Prompt | What it does |
|--------|--------------|
| `new_circuit` | designs, simulates and draws a new circuit from your description |
| `loss_balance` | losses and junction temperatures of a project, part by part |
| `size_heatsink` | largest thermal resistance of the heat sink for a maximum junction temperature |
| `compare_parts` | the same operating point with several parts |

**Resources** can be attached to a message (in Claude Code with `@`): the data of a part
(`jouleon://component/<id>`), a project file and its results (`jouleon://project/<name>` and
`jouleon://project/<name>/result`), and with the app the open project (`jouleon://project/current`).

## Other MCP clients

Any client that starts a local (stdio) server works, for example editors. The usual entry is:

```json
{
  "mcpServers": {
    "jouleon": {
      "command": "/full/path/to/jouleon",
      "args": ["mcp", "--project-dir", "/full/path/to/jouleon-projects"]
    }
  }
}
```

On Windows write the path with double backslashes: `"C:\\Tools\\jouleon\\jouleon.exe"`. `--project-dir` with
its folder can be left out. For clients that connect to an address, `jouleon mcp --http` starts the server on
`http://127.0.0.1:8765/mcp` and prints the access token.

If you build your own program in Rust, the server is the crate
[jouleon-mcp](https://github.com/jouleon/jouleon-mcp); its
[README](https://github.com/jouleon/jouleon-mcp#readme) describes the protocol details.

## Security

- The server writes no files. It reads the `.jouleon` files directly in the project folder you name, and with
  `import_plecs_model` or `workspace_changes_since_tag` a file or folder whose path is given in the call, with
  your user rights.
- Over stdio (the package and the program) only the client that started the server can talk to it.
- Over HTTP it listens on your computer only and refuses every request without the access token.
- Check your download against `SHA256SUMS` of the release. The Windows program is not code-signed.

## If it does not work

| What you see | What helps |
|--------------|------------|
| `claude mcp list` shows `Failed to connect` | Start the same command in the terminal. If it waits without a message, the server is fine and the path in the entry is wrong. Otherwise it says what is missing. |
| The server stops at once with a message about the project directory | The folder after `--project-dir` does not exist. Create it or correct the path. |
| Windows blocks `jouleon.exe` | Right-click the downloaded zip file before unpacking, **Properties → Unblock**. |
| `401 Unauthorized` or `Needs authentication` with the app | The token has changed. Copy the command in Jouleon's settings again, run `claude mcp remove jouleon`, then the new command. |
| Claude Desktop on a Mac refuses the package | It holds programs for Windows and Linux only, see [Which way fits me?](#which-way-fits-me) |
| Claude does not use Jouleon | Name it: "Use Jouleon for this." In Claude Code `/mcp` shows whether the server is connected. |
| Claude does not know `schematic_create` | The server is older than v3.11.1. Install the current release. |
| **Extensions** is missing in Claude Desktop | Your organisation has switched extensions off; ask its administrator. |

Still stuck? [Open an issue](https://github.com/jouleon/jouleon/issues) with the message you see.
