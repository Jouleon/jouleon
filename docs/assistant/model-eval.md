# Assistant eval with real local models

Measured on 2026-11-30 (task P6-LLM-02) on branch `agent/P6-LLM-02-model-check`, base commit
`e95e6c9` (bundle `agent/P6-AI-01-assistant`). All numbers below come from the runs described
here; nothing is estimated unless marked.

## Setup

- Machine: cloud container, 4 vCPU (Intel Xeon @ 2.10 GHz), 15 GiB RAM, no GPU.
- Build: `cargo build --release -p jouleon-cli --features local` (llama.cpp via `llama-cpp-2`,
  CPU only).
- Command per prompt: `jouleon assistant --eval --json --model <gguf> --lang <de|en>
  --prompts <file with one prompt>`. Each of the 8 built-in prompts
  ([`tests/assistant/prompts.json`](../../tests/assistant/prompts.json)) ran in its own
  process so that wall time and peak RSS (`VmHWM` from `/proc/<pid>/status`, sampled every
  0.5 s) can be given per prompt. Wall time includes loading the model.
- Defaults of the local backend: compact tool set, greedy decoding (temperature 0), grammar-
  constrained JSON output.

## Model files

Each file was downloaded from the URL in `crates/jouleon-llm/src/models.rs` and hashed with
`sha256sum`; hash and size match the LFS object listed by the Hugging Face API. Licences as
stated on the model cards on 2026-11-30.

| model | file(s) | size / B | SHA-256 | licence |
|---|---|---|---|---|
| Qwen2.5-1.5B-Instruct Q4_K_M | `qwen2.5-1.5b-instruct-q4_k_m.gguf` | 1 117 320 736 | `6a1a2eb6…4e9407e` | Apache-2.0 |
| Qwen2.5-7B-Instruct Q4_K_M | `qwen2.5-7b-instruct-q4_k_m-00001-of-00002.gguf` | 3 993 201 344 | `dfce12e3…0580db` | Apache-2.0 |
|   | `qwen2.5-7b-instruct-q4_k_m-00002-of-00002.gguf` | 689 872 288 | `539cf93f…3d72a` | |
| Phi-3-mini-4k-Instruct Q4 | `Phi-3-mini-4k-instruct-q4.gguf` | 2 393 231 072 | `8a83c7fb…edef` | MIT |

The 7B Q4_K_M is **split into two files** in the official repository (there is no single-file
`qwen2.5-7b-instruct-q4_k_m.gguf`). `RecommendedModel::extra_parts` lists the second part;
both files must sit in the same directory and `--model` points at the `-00001-of-00002` file.
The 7B run below confirms that llama.cpp loads the split model this way.

Phi-3-mini was hashed but not evaluated in this task.

## Finding: `--lang` does not change `--eval`

`eval::run` asks each prompt in the language stored in the prompt file and overrides the
assistant language, so `--lang` has no effect in `--eval`. With greedy decoding the `--lang de`
and `--lang en` runs of the 1.5B model produced byte-identical answers for all 8 prompts. The
7B model was therefore run once (`--lang de`); the prompts themselves are 4 German and 4
English. Suggestion: document this in the CLI help or reject `--lang` together with `--eval`.

## Results

Checks per prompt as in [example-prompts.md](example-prompts.md#scoring): **tool** (expected
tool called), **args** (schema-valid, no tool error), **nums** (number guard flags nothing),
**cite** (answer quotes a tool-result number). Score = fraction of passed checks.

### Qwen2.5-1.5B-Instruct Q4_K_M: score 37.5 %, 0 of 8 prompts passed

| prompt | tool | args | nums | cite | tools called | wall time / s | peak RSS / GiB |
|---|---|---|---|---|---|---|---|
| `buck-losses` | ✗ | ✓ | ✗ | ✗ | – | 74 | 2.05 |
| `b6-losses` | ✗ | ✓ | ✓ | ✗ | – | 61 | 2.05 |
| `tj-step` | ✗ | ✓ | ✓ | ✗ | – | 85 | 2.05 |
| `zth` | ✗ | ✗ | ✗ | ✗ | – | 189 | 2.05 |
| `components` | ✗ | ✗ | ✓ | ✓ | list_components | 144 | 2.06 |
| `busbar-rl` | ✓ | ✗ | ✓ | ✗ | field2d_extract_rl | 150 | 2.05 |
| `inductor-losses` | ✗ | ✓ | ✗ | ✗ | – | 77 | 2.05 |
| `project-eval` | ✗ | ✓ | ✓ | ✗ | – | 85 | 2.05 |

Times are from the `--lang de` run; the `--lang en` run was within ±13 s per prompt
(60–196 s).

Observations:

- The model mostly **answers without calling a tool**, often starting with a fake
  `Tool result: …` that echoes the prompt's inputs (buck, B6, project-eval, inductor).
- **Invented numbers**: `inductor-losses` invented core loss, winding loss, total loss and
  efficiency; `buck-losses` invented 200 (kHz) and 25 (°C). The number guard caught all of them.
- `zth`: degenerated into a repetition loop (`100 ms, 100 ms, …`) and was cut at 1024 tokens
  (backend error, no answer).
- `components`: called `list_components` with an unknown property `id` (schema error), never
  `get_component`.
- `busbar-rl`: right tool, but the `materials` object missed `sigma` → tool error.
- Peak RSS 2.05 GiB; the recommended minimum of 4 GiB in `models.rs` is enough.

Verdict: **not usable** as the default assistant model; at most as a fallback for machines with
< 8 GiB RAM, with the guard visible.

### Qwen2.5-7B-Instruct Q4_K_M (split file): score 68.8 %, 3 of 8 prompts passed

| prompt | tool | args | nums | cite | tools called | wall time / s | peak RSS / GiB |
|---|---|---|---|---|---|---|---|
| `buck-losses` | ✓ | ✓ | ✓ | ✓ | buck_losses | 613 | 7.92 |
| `b6-losses` | ✓ | ✓ | ✓ | ✓ | b6_losses | 616 | 7.92 |
| `tj-step` | ✗ | ✓ | ✓ | ✗ | – | 297 | 7.92 |
| `zth` | ✓ | ✓ | ✓ | ✓ | thermal_impedance | 584 | 7.92 |
| `components` | ✗ | ✓ | ✓ | ✓ | list_components | 643 | 7.92 |
| `busbar-rl` | ✓ | ✗ | ✓ | ✗ | field2d_extract_rl | 537 | 7.92 |
| `inductor-losses` | ✓ | ✗ | ✓ | ✗ | magnetics_losses | 555 | 7.92 |
| `project-eval` | ✗ | ✓ | ✗ | ✗ | – | 283 | 7.92 |

Observations:

- Correct tool and schema-valid arguments for buck, B6 and Z_th; answers quote the tool
  results.
- `tj-step`: explained what it *would* do ("Let's calculate …") and stopped without calling
  `thermal_step_response`.
- `components`: listed the library correctly but did not fetch the full record with
  `get_component`.
- `busbar-rl`: left out `r_return` → tool error; the model then asked the user for it (sensible
  behaviour, but scored as failure).
- `inductor-losses`: passed both `steinmetz` and `material` → tool error; the model then asked
  the user to choose (sensible, scored as failure).
- `project-eval`: did not call `evaluate_project`, wrote a fake `Tool result: {…}` with
  **invented numbers** (16.32, 103.3, 0.8); the number guard flagged all of them.
- `b6-losses`: lists one loss line twice (diode recovery and diode switching both 8.49 W) and
  says "Gesamtvorzeigeverlust" (garbled German). All numbers passed the guard, i.e. they occur in
  the tool result.
- Wall time 4.7–10.7 min per prompt on 4 vCPU; too slow for interactive use on such a machine
  (desktop CPUs with more cores and AVX-512/Apple Silicon will be faster; not measured).
- Peak RSS 7.92 GiB; the recommended minimum of 10 GiB in `models.rs` fits.

Verdict: **usable with the number guard**, clearly better than 1.5B. Main weaknesses are
(a) stopping before the tool call, (b) multi-step prompts (list → get), (c) nested arguments of
the field and magnetics tools.

## Suggested follow-ups of the first run

1. Treat a final answer that starts with `Tool result:` without a preceding tool call as a
   guard violation (both models fake tool output this way).
2. Retry once with a hint when a tool returns a missing-argument error the model could fill
   from the prompt (`busbar-rl`, `inductor-losses`).
3. Add a repetition stop / lower `max_tokens` for the local backend (1.5B `zth` loop).
4. Make `--lang` with `--eval` an error or document that the prompt's language wins.
5. Evaluate Phi-3-mini; re-run on a typical desktop CPU to give realistic latency.

## Second run: after P6-LLM-02 hardening (2026-11-30)

Changes on branch `agent/P6-LLM-02-model-check` (commits `9e34b4f` and the follow-up):

1. **Forced tool call**: `GenerateOptions::require_tool_call`; with `AssistantConfig::local`
   the first model turn after a user message may only be a tool call or `{"no_tool": reason}`
   (GBNF), the latter answered with a short fixed hint (`Language::no_tool_answer`).
2. **Invented tool results**: an answer that says "tool result" (en/de wording) or starts with
   JSON, without a tool call for this message, is discarded (`AssistantEvent::Retry`), retried
   once with a hint, then `AssistantError::InventedToolResult`.
3. **Loops**: repetition penalty 1.1 over the last 64 tokens and a loop stop (block of ≤ 16
   tokens repeated ≥ 4 times over ≥ 32 tokens) in `LocalBackend` (`LocalOptions::
   repeat_penalty`, `stop_on_loop`).
4. **KV cache prefix reuse**: the llama.cpp context is kept; only the prompt suffix after the
   common token prefix is evaluated.
5. **`--lang` with `--eval`** now forces that language (`eval::run_in`); without it each
   prompt keeps its own. The report has `elapsed_s` per prompt.
6. **Tool error hints**: the tool message to the model is `{"error", "hint"}`; the hint names
   the missing field with its schema description and unit, or says "pass only one of a and b".
   Tool schemas and the user-visible error are unchanged.
7. After a failed tool call the next turn is forced again (at most 2×,
   `assistant::MAX_REPAIRS`); if the model answers `no_tool` there, it is asked once more
   without constraint and answers from what it has.

Also fixed: the grammar allowed 3-digit exponents (`4.22E601`), which overflow f64 and failed
to parse; now at most 2 digits.

Setup as above, but all 8 prompts in **one process** (`jouleon assistant --eval --json`), so
the times below are per prompt from the report's `elapsed_s` (no model load; cache shared
between prompts, each prompt still a fresh conversation). Peak RSS of the whole process.

### Qwen2.5-1.5B-Instruct Q4_K_M: 37.5 % → **65.6 %**, 0 → **2 of 8** passed

Run after change 7 (`v4`; the run before change 7 gave the identical score and tool calls).

| prompt | tool | args | nums | cite | tools called | time / s |
|---|---|---|---|---|---|---|
| `buck-losses` | ✓ | ✓ | ✓ | ✓ | buck_losses | 123 |
| `b6-losses` | ✓ | ✓ | ✗ | ✓ | b6_losses | 98 |
| `tj-step` | ✓ | ✗ | ✓ | ✗ | thermal_step_response | 91 |
| `zth` | ✓ | ✓ | ✓ | ✓ | thermal_impedance | 105 |
| `components` | ✓ | ✗ | ✓ | ✓ | list_components, get_component, buck_losses | 111 |
| `busbar-rl` | ✓ | ✗ | ✓ | ✗ | field2d_extract_rl | 101 |
| `inductor-losses` | ✗ | ✗ | ✓ | ✗ | buck_losses | 93 |
| `project-eval` | ✓ | ✗ | ✓ | ✗ | evaluate_project | 103 |

Peak RSS 2.06 GiB, total 826 s. Right tool in 7 of 8 prompts (before: 1 of 8); no invented
tool results any more. Remaining errors are wrong arguments: `tj-step` passes `foster` and
`cauer`, `busbar-rl` picks template `coaxial_coils`, `inductor-losses` calls `buck_losses` with
a made-up component id, `project-eval` leaves out `format_version`, `components` passes an
unknown `id` to `list_components`; `b6-losses` states two sums that are not in the tool result
(the guard flags them).

### Qwen2.5-7B-Instruct Q4_K_M: 68.8 % → **75.0 %**, 3 → **4 of 8** passed

Full run before change 7 (`v2`, 71.9 %); the four prompts that did not pass were run again
after change 7 (`v4`). Change 7 only acts after a failed tool call, which did not happen in
the four passing prompts, so the table combines both runs.

| prompt | tool | args | nums | cite | tools called | time / s | run |
|---|---|---|---|---|---|---|---|
| `buck-losses` | ✓ | ✓ | ✓ | ✓ | buck_losses | 441 | v2 |
| `b6-losses` | ✓ | ✓ | ✓ | ✓ | b6_losses | 403 | v2 |
| `tj-step` | ✓ | ✓ | ✓ | ✓ | thermal_step_response | 403 | v2 |
| `zth` | ✓ | ✓ | ✓ | ✓ | thermal_impedance | 414 | v2 |
| `components` | ✓ | ✓ | ✗ | ✓ | list_components, get_component | 419 | v4 |
| `busbar-rl` | ✓ | ✗ | ✓ | ✗ | field2d_extract_rl | 364 | v4 |
| `inductor-losses` | ✓ | ✗ | ✓ | ✗ | magnetics_losses | 414 | v4 |
| `project-eval` | ✗ | ✗ | ✓ | ✗ | half_bridge_losses | 383 | v4 |

Peak RSS 7.93 GiB. Times 6–8 min per prompt on 4 vCPU (first run: 4.7–10.7 min incl. model
load, with fewer model turns per prompt).

Observations:

- `tj-step` now passes (forced call instead of "let's calculate").
- `components` now calls `get_component` too; the guard flags "25 °C", which the model wrote
  for the key `R_DS_ON_25` (the tool result has no separate 25 °C value).
- `busbar-rl` and `inductor-losses`: the model reads the hint correctly ("the return radius is
  50 mm, use 0.05 m", "use Steinmetz and omit material") but in the forced repair turn always
  chose `no_tool`, then explained the error instead of calling again. Change 7 therefore did
  not help with this model; it costs one short extra turn after an error.
- `project-eval`: calls `half_bridge_losses` with the part ids instead of `evaluate_project`.
- The eval counts a call that returned an error as `args` failure even if a later call would
  succeed, so a repaired call would still not pass `args`.

### Not reached: 7B ≥ 7 of 8

What stands between 4/8 and 7/8, and why it was not changed here:

1. Optional schema members that a template needs (`geometry.r_return` for `busbar`) and
   mutually exclusive members (`core.steinmetz` vs `core.material`) cannot be expressed in the
   grammar without changing the tool schemas (MCP contract, needs a contract task). A
   per-tool `oneOf`/template-dependent `required` in the schema, mapped to GBNF alternatives,
   would make both prompts pass by construction.
2. Tool choice for `project-eval` (half_bridge_losses vs evaluate_project): a prompt-level
   rule ("a pasted .jouleon project → evaluate_project") or a description tweak in
   `tools.rs` (contract file).
3. Guard false positive "25 °C" from a key name like `R_DS_ON_25` (guard change, owner
   jouleon-ai).
4. Decide whether `args` should accept an errored call that was repaired in the same turn.

Raw reports (JSON) of all runs are not committed; they were produced with the commands above.

## Third run: V1-AI-01 schema and context changes (2026-11-30)

Changes on branch `agent/V1-AI-01-assistant-context` (#166 items 1 to 4, #168):

1. Template-dependent `required` in the field tools (`allOf` of `if`/`then` on `template`,
   e.g. busbar needs `geometry.width`, `thickness`, `r_return` and `materials`), `oneOf`
   `core.steinmetz` | `core.material`, and kind-dependent fields of the magnetics waveforms
   (`current`, `flux`, `f_r`). The GBNF generator turns them into object alternatives, so the
   local model cannot leave such a field out or send both alternatives.
2. evaluate_project is named as the tool for a pasted project (tool descriptions, compact set,
   system prompt rule 7).
3. The number guard accepts a reference temperature taken from a key name (`r_ds_on_25` →
   25 °C).
4. Compact `field2d_extract_rl` describes the templates by conductor shape; variant objects
   are generated discriminator first, then in schema order; local tool results are cut at
   2 000 instead of 3 000 characters (the inductor prompt needed 8 387 tokens of 8 192 once
   its call succeeded).

Setup as in the first run (Qwen2.5-7B-Instruct Q4_K_M split file, same SHA-256), but **one
process per prompt** (`--prompts` with a single prompt), because the container's memory
cgroup was shared with other agents' builds and a whole-eval process was OOM-killed twice.
Wall time per prompt includes loading the model; the machine was shared (load average 3.6
to 6 on 4 vCPU), so times are upper bounds. Peak RSS 8.2 to 8.3 GiB.

### Qwen2.5-7B-Instruct Q4_K_M: **6 of 8** passed, score **84.4 %** (27 of 32 checks)

Final code (`ab0fc09`, run `v3`, all 8 prompts):

| prompt | tool | args | nums | cite | tools called | wall time / s |
|---|---|---|---|---|---|---|
| `buck-losses` | ✓ | ✓ | ✓ | ✓ | buck_losses | 327 |
| `b6-losses` | ✓ | ✓ | ✓ | ✓ | b6_losses | 319 |
| `tj-step` | ✓ | ✓ | ✓ | ✓ | thermal_step_response | 315 |
| `zth` | ✓ | ✓ | ✓ | ✓ | thermal_impedance | 318 |
| `components` | ✗ | ✓ | ✗ | ✓ | list_components | 426 |
| `busbar-rl` | ✓ | ✗ | ✗ | ✗ | field2d_extract_rl | 638 |
| `inductor-losses` | ✓ | ✓ | ✓ | ✓ | magnetics_losses | 350 |
| `project-eval` | ✓ | ✓ | ✓ | ✓ | evaluate_project | 423 |

An earlier run in this task (`dfea984`, before changes 4 and the waveform conditions) also
passed 6 of 8, but a different six: `components` passed (list_components, get_component,
"25 °C" no longer flagged), `inductor-losses` failed (triangle current without `duty`) and
`busbar-rl` failed (template `round_wire`). The target of 7 of 8 in one run was **not
reached**.

Observations:

- `project-eval` now passes: evaluate_project with the pasted project, all numbers from the
  result (it calls the switching loss "Wechselrichter-Verluste", wrong wording).
- `inductor-losses` passes since the waveform conditions; the model's core loss (0.112 W)
  differs from the one of the example call (0.306 W), so its flux arguments differ from the
  prompt's (the eval does not compare argument values; not investigated).
- `busbar-rl`: right template and geometry (busbar, 0.01 × 0.002 m, r_return 0.05 m) but no
  `frequencies` (optional, default DC), so the 100 kHz point is missing; the answer then
  misreads the exponents of the result (it writes 0.862 Ω/m and 5.84 µH/m; the DC resistance
  of a 10 mm × 2 mm copper bar is 1/(σ·A) = 8.62e-4 Ω/m); the guard flags both numbers.
- `components`: with the changed prompt text the model stopped after list_components and
  wrote "5 mΩ" for the GaN part's 50 mΩ (flagged). Greedy decoding makes the result depend
  on small prompt changes; one run per prompt is not a stable measure.

### Remaining gaps (follow-up)

1. `field2d_extract_rl`: `frequencies` is optional (default `[0]`); a question with "DC and
   100 kHz" needs it. Options: make `frequencies` required for the local grammar only, or a
   repair hint when the user's message names a frequency that no call used.
2. Small exponents in tool results (`8.62e-4`) are misread by the 7B model; results in
   engineering units (`r_mohm_per_m`) or a formatted summary line per result would help.
3. Multi-step prompts (list → get) are not stable under greedy decoding; consider forcing a
   tool call again after a list result when the message names an id that was not fetched.
4. The eval needs several runs (or sampling with seeds) to give a stable score.
