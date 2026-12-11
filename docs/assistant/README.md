# The Jouleon assistant

Jouleon 0.4 has a built-in assistant that answers questions about losses, temperatures and
parts by calling Jouleon's own tools (the same ones the MCP server and the Python package offer).
The model only chooses the tools and their inputs and explains the results; **every number is
computed by Jouleon**, never by the model.

The assistant is **off by default**. Jouleon works completely without it, and nothing is loaded
or downloaded until you turn it on.

The app shows German labels by default; the English labels are given here, with the German one in
quotes where it differs.

## Turning it on

Open "Einstellungen" (Settings) → "Assistent" and choose one of:

| Mode | German label | What runs where |
|------|--------------|-----------------|
| Off | "Aus" | Default. No model, no network. |
| Local model | "Lokales Modell" | A GGUF model runs on this computer through llama.cpp. **No data leaves the device.** |
| Cloud | "Cloud" | The Anthropic API with your own API key, only after you confirm the opt-in dialog. |

"Sprache des Assistenten" sets the language of the answers (German or English).

Open the assistant panel with the rail button or **Ctrl+Shift+A** ("Assistent ein-/ausblenden").
"Beispiele" offers example questions, "Abbrechen" stops an answer, "Gespräch leeren" starts over.
Each answer has a collapsible list of the tool calls it made ("Werkzeugaufrufe"), with their
arguments ("Argumente") and results ("Ergebnis").

## Local models

Under "Empfohlene Modelle" Jouleon offers these models for download ("Herunterladen"). The files
are stored in Jouleon's data folder under `models/`, and **every file is checked against a
SHA-256 hash** that was verified on 2026-11-30 before it is used ("SHA-256 wird geprüft …").

| Model | Download | RAM (recommended minimum) | Licence |
|-------|----------|---------------------------|---------|
| Qwen2.5 1.5B Instruct (Q4_K_M) | 1.1 GB | 4 GiB | Apache-2.0 |
| Phi-3 mini 4k Instruct (Q4) | 2.4 GB | 6 GiB | MIT |
| Qwen2.5 7B Instruct (Q4_K_M), two files | 4.7 GB | 10 GiB | Apache-2.0 |

The RAM figures are Jouleon's own estimates for CPU inference (model file + context + the app),
not values from the model vendors. Start with Qwen2.5 1.5B; the 7B model follows the tool
format more reliably but is slower. Qwen2.5 3B is deliberately not offered: its weights are not
under an open licence.

You can also choose any other GGUF file with "Datei wählen …" ("Modelldatei (.gguf)"). "Kontextgröße
(Token)" and "Threads" ("0 = alle Kerne", all cores) tune the local model.

**Compact tool set.** A local model sees a compact subset of the tools (about 23 500 characters
of tool text instead of about 70 000): the component library, buck, half-bridge and B6 losses,
Z_th and T_j(t) of a Foster network, `evaluate_project`, `field2d_extract_rl`,
`magnetics_losses`, the datasheet import, and since v2.12.0 also `optimize_design`,
`load_profile_simulate` and `magnetics_design` (#287). Their descriptions are shorter and rarely
used options are left out of their schemas (for example litz and foil conductors in the
designer, lifetime models in the load profile, F_R models in `magnetics_losses`);
`field2d_extract_rl` must name its frequencies (0 = DC); the surrogate-assisted search of
`optimize_design` (`surrogate`, `surrogate_model`, `max_rounds`, since v2.13.0) is only in
the full set. The tools themselves and the MCP schemas are unchanged. Projects of the other topologies go through `evaluate_project`; the
schematic tools, mission and lifetime tools, `transformer_design`, `measurement_chain` and the other field tools
need a cloud model or `--tools full`. The local context window defaults to 12 288 tokens
(`--n-ctx` on the command line).

Data folder: `~/.local/share/jouleon` (Linux), `~/Library/Application Support/jouleon` (macOS),
`%LOCALAPPDATA%\jouleon` (Windows).

**Hardware:** the local model runs on the CPU (on macOS also on the GPU through Metal). On x86-64
it needs a processor with AVX2 (Intel from 2013 / Haswell, AMD from 2015 / Excavator). The
desktop packages build llama.cpp for this common instruction set, not for the build machine.
Android and iOS have no local model yet.

## Cloud (opt-in)

The cloud mode uses the Anthropic API (`api.anthropic.com`) with your own API key ("API-Schlüssel
(Anthropic)"). Before it is switched on, a dialog ("Cloud-Assistent einschalten?") states what
leaves the device; it stays off until you tick the box and press "Cloud einschalten".

**What is sent**, with every message:
- the conversation text (your questions and the answers), and
- the results of the Jouleon tools the assistant calls: input values and computed losses,
  temperatures and part data.

**What is not sent:** project files are not uploaded, and the calculations still run in Jouleon on
your computer. The data is processed under the terms of your Anthropic API account.

You can withdraw the consent at any time ("Zustimmung zurückziehen"). The panel shows a badge
"lokal" or "Cloud" so you always see which mode is active.

**API key storage:** the key is stored **unencrypted** in `assistant.json` in Jouleon's config
folder, readable only by your user account (file mode 600 on Linux and macOS), not in the
operating system's keychain.

## Marked numbers

Jouleon checks every number in an answer against the tool results and your own messages. A number
it cannot trace is **highlighted** (tooltip "nicht durch ein Werkzeug belegt / not backed by a tool
result"), and the answer says how many there are. Treat marked numbers as unverified.

This check is **best effort**: it compares values (with SI prefixes and units), not meaning. It
does not prove an answer right, and a number can match a tool result by chance. Small integers
(0 to 10), years and text in code spans are not checked. The tool calls of each answer are always
shown, so you can check the inputs the model chose.

## The open project

The assistant can work on a project as context (the app passes the project that is open; on the
command line `--project <file.jouleon>`). Then:

- a short summary of the project (name, study and operating point as written, parts, thermal
  setup, embedded components; at most 1200 characters) is added to the model's instructions;
- "evaluate my project" works without pasting it: `evaluate_project` and `validate_project` use
  the open project when the model leaves out the `project` argument (a project the model passes
  explicitly still wins);
- `list_components` and `get_component` also show the components stored in the project
  (`origin: "project"`);
- numbers quoted from the project are not marked as unverified.

The project goes to the model only as that summary and, when a tool is called, to the tool. With
the cloud backend, the summary and the tool results leave the device like every other message.

## Datasheet import

"Einstellungen" → "Eigene Bauteilbibliothek" → "Datenblatt importieren …" reads a PDF datasheet
(MOSFET, IGBT, diode) and proposes values. **Nothing is stored without your confirmation:**

1. Choose the PDF. Jouleon reads it locally ("PDF wird gelesen …") and proposes values with the
   unit as printed, the page and a quote ("Datenblatt prüfen").
2. With the assistant on, "Mit Assistent ergänzen" adds the values the model finds. They are
   marked as coming from the assistant and are unconfirmed, like all others.
3. Compare every value with the datasheet and press "Bestätigen" (confirm), "Ändern" (edit) or
   "Eingeben" (enter a missing value). Required values ("Pflicht") must be confirmed or entered.
4. Fill in the document data (part number, manufacturer, title, revision) and an ID; IDs
   `example-*` are reserved for Jouleon's generic example parts.
5. "In Bibliothek speichern" stores the part with the datasheet, revision and page as the source
   of every value in `user_library.json` in the data folder.

Parts of your own library cannot be selected in projects yet (planned follow-up).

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
