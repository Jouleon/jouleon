# The Jouleon assistant

Jouleon 0.4 has a built-in assistant that answers questions about losses, temperatures and
parts by calling Jouleon's own tools (the same ones the MCP server and the Python package offer).
The model only chooses the tools and their inputs and explains the results; **every number is
computed by Jouleon**, never by the model.

The assistant is **off by default**. Jouleon works completely without it, and nothing is loaded
or downloaded until you turn it on.

## Turning it on

Open "Settings" → "Assistant" and choose one of:

| Mode | Label | What runs where |
|------|-------|-----------------|
| Off | "Off" | Default. No model, no network. |
| Local model | "Local model" | A GGUF model runs on this computer through llama.cpp. **No data leaves the device.** |
| Cloud | "Cloud" | Claude from Anthropic, only after you confirm the opt-in dialog: the Anthropic API with your own API key, or (desktop) your Claude subscription through your own Claude Code. |

The "Language" setting ("Settings" → "Language") sets the language of the answers (German or English).

Type into the input line of the conversation; **Ctrl+Shift+A** goes there. The start page offers
example questions, the stop button ends an answer, "New conversation" starts over.
Each answer has a collapsible list of the tool calls it made ("Tool calls"), with their
arguments ("Arguments") and results ("Result").

## Local models

Under "Recommended models" Jouleon offers these models for download ("Download"). The files
are stored in Jouleon's data folder under `models/`, and **every file is checked against a
SHA-256 hash** that was verified on 2026-11-30 before it is used ("Checking SHA-256 …").

| Model | Download | RAM (recommended minimum) | Licence |
|-------|----------|---------------------------|---------|
| Qwen2.5 1.5B Instruct (Q4_K_M) | 1.1 GB | 4 GiB | Apache-2.0 |
| Phi-3 mini 4k Instruct (Q4) | 2.4 GB | 6 GiB | MIT |
| Qwen2.5 7B Instruct (Q4_K_M), two files | 4.7 GB | 10 GiB | Apache-2.0 |

The RAM figures are Jouleon's own estimates for CPU inference (model file + context + the app),
not values from the model vendors. Start with Qwen2.5 1.5B; the 7B model follows the tool
format more reliably but is slower. Qwen2.5 3B is deliberately not offered: its weights are not
under an open licence.

You can also choose any other GGUF file with "Choose file …" ("Model file (.gguf)"). "Context size
(tokens)" and "Threads" ("0 = all cores") tune the local model.

**Compact tool set.** A local model sees a compact subset of the tools (about 27 200 characters
of tool text instead of about 220 000): the component library, buck, half-bridge and B6 losses,
Z_th and T_j(t) of a Foster network, `evaluate_project`, `field2d_extract_rl`,
`magnetics_losses`, the datasheet import, and since v2.12.0 also `optimize_design`,
`load_profile_simulate` and `magnetics_design` (#287), and since v3.1.0 `lc_from_parameters`
(L or C from core, wire, coax, microstrip or plate parameters) and `converter_filter_design`
(L and C_out of a buck, boost, flyback, push-pull or full bridge for a given ripple), and since
v3.8.0 `controller_design` (gains and margins of a PI or PID voltage controller for a buck or
boost). Their descriptions are shorter and rarely
used options are left out of their schemas (for example litz and foil conductors in the
designer, lifetime models in the load profile, F_R models in `magnetics_losses`);
`field2d_extract_rl` must name its frequencies (0 = DC); the surrogate-assisted search of
`optimize_design` (`surrogate`, `surrogate_model`, `max_rounds`, since v2.13.0) is only in
the full set. The tools themselves and the MCP schemas are unchanged. Projects of the other topologies go through `evaluate_project`; the
schematic tools, `propose_schematic` (schematic from a picture of a drawn circuit, v3.11.0), `switching_edge`, `double_pulse_test`, `conducted_emission`, `emc_filter_design`, `emc_filter_response`, `emc_trade_off`, `radiated_emission`, `signal_analysis`, `circuit_losses`, `circuit_frequency_response`, `nonlinear_characteristic`, `import_plecs_model`, mission and lifetime tools, `transformer_design`, `measurement_chain`, `workspace_changes_since_tag` and the other field tools
need a cloud model or `--tools full`. The local context window defaults to 12 288 tokens
(`--n-ctx` on the command line).

Data folder: `~/.local/share/jouleon` (Linux), `~/Library/Application Support/jouleon` (macOS),
`%LOCALAPPDATA%\jouleon` (Windows).

**Hardware:** the local model runs on the CPU (on macOS also on the GPU through Metal). On x86-64
it needs a processor with AVX2 (Intel from 2013 / Haswell, AMD from 2015 / Excavator). The
desktop packages build llama.cpp for this common instruction set, not for the build machine.
Android and iOS have no local model yet.

## Cloud (opt-in)

The cloud mode uses the Anthropic API (`api.anthropic.com`) with your own API key ("API key
(Anthropic)"). Before it is switched on, a dialog ("Turn on the cloud assistant?") states what
leaves the device; it stays off until you tick the box and press "Turn on cloud".

**What is sent**, with every message:
- the conversation text (your questions and the answers), and
- the results of the Jouleon tools the assistant calls: input values and computed losses,
  temperatures and part data.

**What is not sent:** project files are not uploaded, and the calculations still run in Jouleon on
your computer. The data is processed under the terms of your Anthropic API account.

You can withdraw the consent at any time ("Withdraw consent"). The panel shows a badge
"local" or "Cloud" so you always see which mode is active.

**API key storage:** the key is stored **unencrypted** in `assistant.json` in Jouleon's config
folder, readable only by your user account (file mode 600 on Linux and macOS), not in the
operating system's keychain.

### Claude subscription instead of an API key (desktop)

On Linux, Windows (and later macOS) the cloud mode can run on your Claude subscription (Pro,
Max, Team, …) instead of an API key: "How to reach Claude" → "Claude subscription". Jouleon then
starts your own, installed and signed-in **Claude Code** command line (`claude -p`) once per
model turn. Claude Code signs in by itself; Jouleon offers no claude.ai login and never reads,
stores or forwards a Claude token. Usage counts against your plan's limits. The API key stays
the default; Android always uses the API key.

1. Install Claude Code (https://code.claude.com/docs/en/setup) and sign in once: run `claude` in
   a terminal and use `/login`.
2. In Jouleon: "Settings" → "Assistant" → "Cloud" → "Claude subscription", then "Test
   connection". It shows "signed in", "not signed in" or "not found".
3. Jouleon looks for `claude` on `PATH` and in the installer folders (`~/.local/bin`,
   `~/.claude/local`, Homebrew, npm global, `%USERPROFILE%\.local\bin\claude.exe`,
   `%APPDATA%\npm\claude.cmd`). If it is elsewhere, enter the path in "Path to claude".

Each turn runs in a new empty temporary folder (deleted afterwards) with Claude Code's own tools,
MCP servers, user/project settings and session history switched off
(`--tools "" --strict-mcp-config --setting-sources "" --no-session-persistence --max-turns 1`).
The conversation loop, the Jouleon tools and the number check stay in Jouleon: Claude answers in
the same JSON reply format as Gemini Nano on Android, without native tool use. Replies can
therefore be a little less reliable than with the API key, and each turn has a start-up
overhead of about 1–3 s. "Cancel" ends the running `claude` process. The same consent dialog
applies: the conversation and the tool results go to Anthropic through Claude Code under your
plan's terms. The model name field is passed as `--model`.

## Marked numbers

Jouleon checks every number in an answer against the tool results and your own messages. A number
it cannot trace is **highlighted** (tooltip "not backed by a tool
result"), and the answer says how many there are. Treat marked numbers as unverified.

This check is **best effort**: it compares values (with SI prefixes and units), not meaning. It
does not prove an answer right, and a number can match a tool result by chance. Small integers
(0 to 10), years and text in code spans are not checked. The tool calls of each answer are always
shown, so you can check the inputs the model chose.

## The open project

The assistant can work on a project as context (the app passes the project that is open; on the
command line `--project <file.jouleon>`). Then:

- a short summary of the project (name, study and operating point as written, element values of an
  own circuit without the controller script, parts, thermal
  setup, embedded components; at most 1200 characters) is added to the model's instructions;
- "evaluate my project" works without pasting it: `evaluate_project` and `validate_project` use
  the open project when the model leaves out the `project` argument (a project the model passes
  explicitly still wins);
- `list_components` and `get_component` also show the components stored in the project
  (`origin: "project"`);
- numbers quoted from the project are not marked as unverified.

The project goes to the model only as that summary and, when a tool is called, to the tool. With
the cloud backend, the summary and the tool results leave the device like every other message.

## Operating the app

In the app (since v3.4.0, on phones since v3.5.0) the assistant can also operate the app: open a
view, start or open a project, change values, calculate, plot, and take its last change back. These
app actions are defined in `jouleon-ai` (`app_actions.rs`) and carried out by the app:

- Every change is shown first, with old and new values, and waits for "Apply and calculate" (switch
  at the input line: "Changes: apply directly").
- The cards in the conversation are written by the app from what it did, never by the model.
- No action saves, deletes or publishes files or changes settings, consent or keys.
- The same actions work as typed commands (`f_sw 400k`, `/new buck v_in=48`) without any model
  (`commands.rs`).
- MCP and Python do not offer them.
- A model with a small context (Gemini Nano on Android, below 10 000 tokens) gets a short tool list:
  the app actions, the loss tools of buck, half bridge and B6, the component list and
  `evaluate_project`; the other tools and long texts are left out (`Assistant::fit_context`).

Conversations are saved on the device. A continued one is sent to the model again, shortened to what
fits its context; answers of a local model are not sent to the cloud.

`jouleon assistant --prompt-set app --eval` measures how well a model uses the actions: it runs
them on an app without a window and compares the project at the end.

## Git workspace

With a Git workspace (user guide, "Sync and versions with Git"), the tool
`workspace_changes_since_tag` (since v3.0.0, #357) answers "what changed since version 1.0.0?":
for a released version (`tag`, e.g. `project/buck/v1.0.0` or `library/v1.2.0`) it lists per file
the status (added, modified, deleted) and the readable value changes with units
(`study.operating_point.f_sw: 200 kHz → 250 kHz`), plus the commits since the tag. It compares
with the working tree (uncommitted changes included) or with the revision `to`; `path` limits
it to one file and `max_commits` (default 50) the commit list. It is **read only**: nothing is
written, fetched or recalculated, so losses and temperatures of either version still come from
`evaluate_project`. It is in the full tool set and over MCP (argument `workspace`: the workspace
folder), not in the compact set and not in the web demo.

## Datasheet import

"Settings" → "User part library" → "Import datasheet …" reads a PDF datasheet
(MOSFET, IGBT, diode) and proposes values. **Nothing is stored without your confirmation:**

1. Choose the PDF. Jouleon reads it locally ("Reading PDF …") and proposes values with the
   unit as printed, the page and a quote ("Review datasheet").
2. With the assistant on, "Complete with assistant" adds the values the model finds. They are
   marked as coming from the assistant and are unconfirmed, like all others.
3. Compare every value with the datasheet and press "Confirm", "Edit" or
   "Enter". Required values ("required") must be confirmed or entered.
4. For a MOSFET, state the freewheeling diode of the E_on measurement and, if the datasheet has it, the E_on
   with the other kind of diode. Leave out what the datasheet does not say.
5. Fill in the document data (part number, manufacturer, title, revision) and an ID; IDs
   `example-*` are reserved for Jouleon's generic example parts.
6. "Save to library" stores the part with the datasheet, revision and page as the source
   of every value in `user_library.json` in the data folder.

Parts of your own library can be chosen in the part pickers of a project; the project keeps a copy.

"Import PLECS model …" on the same card reads the thermal description of a MOSFET in the PLECS XML
format instead (since v3.9.0). The assistant (cloud model or `--tools full`) and MCP clients read such
a file with `import_plecs_model`; the tool saves nothing.

## Command line

The `jouleon` command has the same assistant on the terminal. The prebuilt CLI has no model
backends; build it with the backend you want (llama.cpp needs CMake, a C++ compiler and libclang):

```bash
cargo build --release -p jouleon-cli --features local,cloud

# Chat with a local model (any GGUF file)
target/release/jouleon assistant --model ~/.local/share/jouleon/models/qwen2.5-1.5b-instruct-q4_k_m.gguf

# Chat through the cloud: explicit consent flag and the key in the environment
ANTHROPIC_API_KEY=... target/release/jouleon assistant --cloud --i-consent-to-cloud

# Score a backend on the example prompts (exit code 0 if all pass)
target/release/jouleon assistant --model model.gguf --eval
```

Further options: `--project <file.jouleon>`, `--lang en|de`, `--tools compact|full`,
`--n-ctx <tokens>`, `--max-steps <n>`,
`--prompts <file>` and `--json` for `--eval`; see `jouleon assistant --help`. The example prompts
are described in [example-prompts.md](example-prompts.md).
