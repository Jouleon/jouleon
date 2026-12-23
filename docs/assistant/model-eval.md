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
  ([`crates/jouleon-ai/tests/assistant/prompts.json`](https://github.com/jouleon/jouleon-ai/blob/main/tests/assistant/prompts.json)) ran in its own
  process so that wall time and peak RSS (`VmHWM` from `/proc/<pid>/status`, sampled every
  0.5 s) can be given per prompt. Wall time includes loading the model.
- Defaults of the local backend: compact tool set, grammar-constrained JSON output, sampling
  with temperature 0.2 (top-k 40, top-p 0.95) and the fixed seed 0x4A4F554C. *Correction
  (v2.12.0):* this line said "greedy decoding (temperature 0)" until the fourth run; the
  local backend has sampled with `GenerateOptions::default()` (temperature 0.2) and the fixed
  `LocalOptions::seed` in every run of this file. Each run is reproducible, but it is one
  sample, not the most likely answer.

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
assistant language, so `--lang` has no effect in `--eval`. With the fixed seed the `--lang de`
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
  wrote "5 mΩ" for the GaN part's 50 mΩ (flagged). Sampling with one fixed seed makes the
  result depend on small prompt changes; one run per prompt is not a stable measure.

### Remaining gaps (follow-up)

1. `field2d_extract_rl`: `frequencies` is optional (default `[0]`); a question with "DC and
   100 kHz" needs it. Options: make `frequencies` required for the local grammar only, or a
   repair hint when the user's message names a frequency that no call used.
2. Small exponents in tool results (`8.62e-4`) are misread by the 7B model; results in
   engineering units (`r_mohm_per_m`) or a formatted summary line per result would help.
3. Multi-step prompts (list → get) are not stable with one fixed seed; consider forcing a
   tool call again after a list result when the message names an id that was not fetched.
4. The eval needs several runs (or sampling with seeds) to give a stable score.

## Fourth run: v2.12.0 "local AI quality" (2026-12-08/09)

Changes of v2.12.0 (#173, #287) are listed in the
[release notes](../releases/v2.12.0.md). For the eval they mean: a fifth check **vals**
(`expected_results` for `inductor-losses` and `busbar-rl`), repeated runs with fixed seeds
and majority scoring, the call log with arguments, and `prompt_tokens_max` per prompt.

### Setup

- Machine, model files and build as in the first run (4 vCPU Intel Xeon @ 2.10 GHz, 15 GiB
  RAM, no GPU; Qwen2.5-7B-Instruct Q4_K_M split file, SHA-256 of both parts checked again:
  `dfce12e3…0580db`, `539cf93f…3d72a`; `cargo build --release -p jouleon-cli --features
  local`, one copy of the binary per commit outside `target/`).
- Local defaults: compact tool set, grammar-constrained output, `n_ctx` 12 288, at most 1 024
  tokens per model turn, temperature 0.2 (top-k 40, top-p 0.95), sampler seed per run.
  **Correction:** earlier versions of this file called the decoding "greedy"; it is sampling
  with temperature 0.2 and a fixed seed (see the corrected Setup of the first run).
- Seeds 1246713164, 1246713165, 1246713166 = 0x4A4F554C + 0, 1, 2. The first one is the
  backend's default seed, so run 1 is comparable with E0 and E1a below.
- **One process per prompt × seed:** `jouleon assistant --model <gguf> --eval --prompts
  <file with one prompt> --runs 1 --seed <seed> --json --out <file>`, timeout 3 000 s, driven
  by a shell loop that skips finished reports. A container restart therefore loses at most the
  run in progress. The per-prompt files are the entries of `crates/jouleon-ai/tests/assistant/prompts.json` and
  `crates/jouleon-ai/tests/assistant/prompts_v2.json`, unchanged (checked by comparison), with
  the v2 projects next to them. The aggregation below (k/3 per check, majority ≥ 2 of 3,
  score) is the one of `--runs 3 --seed 0x4A4F554C` (`eval::run_repeated`: seeds base + i,
  every prompt in a fresh conversation); in one process only the KV cache would be shared
  between prompts.
- **Score** of a run = passed checks / all checks of the prompt set in that run
  (`EvalReport::score`): v1 has 6 prompts × 4 checks + 2 prompts × 5 checks (vals for
  `busbar-rl` and `inductor-losses`) = 34 checks, v2 has 3 × 4 = 12. A prompt passes a run
  when it passes all its checks.
- Time per prompt is the report's `elapsed_s` (from the user message to the answer, model
  load not included); one process took 5 to 11 min. **Peak RSS was not sampled** in these
  runs. One `ps` reading during the last run (v2 `igbt-drive-cycle`, seed …166) showed 8.05
  GiB RSS; the third run (`n_ctx` 8 192) measured a peak of 8.2 to 8.3 GiB. Both are below the
  10 GiB `min_ram_bytes` of the 7B model.

Commits (branch `claude/project-thread-m45lli`):

| label | commit | what it adds | runs |
|---|---|---|---|
| E0 | `84ef56f` | WP-A only (eval tooling; loop and compact set as in 2.11.0; code as `60bad7b`, `84ef56f` is docs) | v1 8 × 1, seed …164 |
| E1a | `4db2810` | all work packages and review fixes, before the fix rounds | v1 8 × 1, seed …164 |
| E1 | `e32db22` | fix round 1: compact texts and system prompt name where given values go | v1 8 × 3 |
| fix 2 | `bf1a631` | `58cf72f` + `da1971b` (refusal that names a tool is asked again with an exit; pasted-project hint by intent) + docs | `tj-step` × 3, `project-eval` seeds …164, …165 |
| final | `01b6fac` | re-ask once after an unrepaired failed call (HEAD code) | `tj-step` × 3, `project-eval` seed …166, v2 3 × 3 |

The `fix 2` binary was first built from `58cf72f` and replaced by the `bf1a631` build before
its first run started; all `fix 2` reports come from `bf1a631`.

**Why mixed commits are valid for the six other v1 prompts.** `git diff e32db22 01b6fac`
changes no system prompt text, compact description, schema, grammar or sampling; it adds
three conditional user-role hints. With the same seed, a run in which none of them fires sees
the same model input on both commits. Checked in the 18 `e32db22` runs of `buck-losses`,
`b6-losses`, `zth`, `components`, `busbar-rl` and `inductor-losses`:
- pasted project: no prompt text contains `{` or `format_version`;
- refusal that names a tool: no run ends in a `no_tool` refusal;
- answer after an unrepaired failed call: every call of all 18 runs succeeded (`ok` = true,
  `args` 18/18), so no failed call exists that a later call could have left unrepaired.

### v1 (8 prompts × 3 seeds): **6 of 8** by majority, target 7 of 8 **missed**

| prompt | commit | tool | args | nums | cite | vals | pass | majority | time / s, mean (min–max) | `prompt_tokens_max` |
|---|---|---|---|---|---|---|---|---|---|---|
| `buck-losses` | e32db22 | 3/3 | 3/3 | 2/3 | 3/3 | – | 2/3 | ✓ | 406 (393–428) | 6 769 |
| `b6-losses` | e32db22 | 3/3 | 3/3 | 3/3 | 3/3 | – | 3/3 | ✓ | 419 (386–465) | 6 866 |
| `tj-step` | 01b6fac | 3/3 | 1/3 | 3/3 | 3/3 | – | 1/3 | ✗ | 424 (391–442) | 6 709–6 907 |
| `zth` | e32db22 | 3/3 | 3/3 | 3/3 | 3/3 | – | 3/3 | ✓ | 403 (383–427) | 6 798–6 813 |
| `components` | e32db22 | 3/3 | 3/3 | 3/3 | 3/3 | – | 3/3 | ✓ | 417 (397–436) | 7 193 |
| `busbar-rl` | e32db22 | 3/3 | 3/3 | 1/3 | 3/3 | 3/3 | 1/3 | ✗ | 411 (388–448) | 6 913 |
| `inductor-losses` | e32db22 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | ✓ | 509 (435–640) | 7 746 |
| `project-eval` | bf1a631 (…164, …165), 01b6fac (…166) | 3/3 | 3/3 | 3/3 | 3/3 | – | 3/3 | ✓ | 552 (512–586) | 7 369 |

- Runs passed: **19 of 24**; per seed 8, 5 and 6 of 8.
- Score per seed (34 checks each, assembled from the rows above): 100 % (…164), 91.2 %
  (…165), 94.1 % (…166); mean **95.1 %**, range 91.2 to 100 %.
- `prompt_tokens_max` 6 709 to 7 746 (n_ctx 12 288). A turn needs prompt + 1 024 tokens, so
  with the old 8 192 every prompt above 7 168 tokens would have stopped with a context
  overflow: 13 of the 42 reports of this run (all of `components`, `inductor-losses` and
  `optimise-f-sw`, the three passing `project-eval` runs, one `igbt-drive-cycle`). The largest prompt leaves
  12 288 − 7 746 − 1 024 = 3 518 tokens of margin.

Per commit, for the prompts that were run on several commits:

| prompt | E0 `84ef56f` | E1a `4db2810` | E1 `e32db22` | fix 2 `bf1a631` | final `01b6fac` |
|---|---|---|---|---|---|
| all 8, pass by run | 3/8 (67.6 %) | 4/8 (82.4 %) | 7, 4, 5 of 8 (94.1, 85.3, 88.2 %) | – | – |
| all 8, by majority | – | – | 5/8 (16 of 24 runs, mean 89.2 %) | – | – |
| `tj-step` | ✗ | ✓ | 1/3 | 1/3 | 1/3 |
| `project-eval` | ✗ | ✗ | 0/3 | 2/2 | 1/1 |
| `inductor-losses` | ✗ (vals) | ✗ (vals) | 3/3 | – | – |
| `busbar-rl` | ✗ | ✗ (vals) | 1/3 | – | – |

E0 and E1a are single runs (seed …164) and the comparison rows of this milestone; E0 passed
`buck-losses`, `b6-losses`, `zth`, E1a `buck-losses`, `tj-step`, `zth`, `components`.

Why prompts failed or needed a fix (from the transcripts):

- **`busbar-rl` 1/3:** the call is right in all three runs (template busbar, 10 × 2 mm,
  r_return 0.05 m, σ 58 MS/m, `frequencies` [100000, 0]) and the DC resistance matches
  1/(σ·A) = 862.1 µΩ/m (vals 3/3). Runs …165 and …166 write the inductance per metre as
  "583.7 nH" and "546.9 nH" (result: nH/m); the number guard flags the unit without "/m". That
  is the intended guard behaviour; the guard was not loosened.
- **`tj-step` 1/3 on every commit.** Seed …164 calls `thermal_step_response` with the Foster
  network in seconds and answers 41.15 / 42.53 / 45.00 °C, which matches the closed form
  T_j = 40 °C + 10 W · Σ R_i (1 − e^(−t/τ_i)) = 41.150 / 42.534 / 45.000 °C. Seeds …165 and
  …166:
  - `e32db22`: `no_tool` refusal whose reason names `thermal_step_response` ("However, we can
    use the thermal_step_response tool …").
  - `bf1a631`: the named-tool re-ask leads to a call without `foster` → tool error "give
    exactly one of `cauer` or `foster`"; the model then answers in prose without numbers.
  - `01b6fac`: same first call; the failed-call re-ask leads to a repaired call that passes
    τ in ms as seconds (`tau` 0.1, 2, 50) and answers 40.01 / 40.06 / 41.15 °C. `args` fails
    because the first call failed. The repaired answer is physically wrong (the right values
    are above); a value check would catch it even if `args` accepted repaired calls.
- **`project-eval`** fails 0/3 on `e32db22` (it calls `buck_losses` with the library ids
  instead of `evaluate_project`; …164 also writes a sum "22.15 W" that is not in the result,
  flagged) and passes 3/3 after the pasted-project hint (`bf1a631`, `01b6fac`). The German loss names
  of these answers are garbled ("Wechselwirkungsvorrichtungenverluste" for switching losses);
  no check looks at wording.
- **`buck-losses` …165** writes "1.23 mW" for the low-side conduction loss of 1.23 W
  (flagged). It passes by majority.

**Item 5 of #173 (core loss 0.112 W instead of 0.306 W), cause:** in E0 and E1a the model
passed `core.material` = `example-ferrite` instead of the Steinmetz parameters the question
gives (k = 3 W/m³, α = 1.45, β = 2.6); `flux.f` was 200 kHz in both. The iGSE of the triangle
flux (ΔB 0.1 T, D 0.25, 200 kHz, V_e 5e-6 m³) gives 0.30631 W with the given parameters and
0.11189 W with the library material (k 1.5, α 1.4, β 2.5), computed independently with a
numerical k_i integral; the tool returned 0.11189018929 W in both runs. The plan's
hypothesis (`flux.f` = 100 kHz) was wrong. Fixed in `e32db22` (compact text and system
prompt: given Steinmetz parameters go to `core.steinmetz`, a library material only when the
user names one): `inductor-losses` passes 3/3 including vals.

### v2 (3 prompts × 3 seeds, compact set, `01b6fac`): 1 of 3 by majority

| prompt | tool | args | nums | cite | pass | majority | time / s, mean (min–max) | `prompt_tokens_max` |
|---|---|---|---|---|---|---|---|---|
| `optimise-f-sw` | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | ✓ | 465 (446–489) | 7 504 |
| `inductor-design` | 3/3 | 0/3 | 3/3 | 0/3 | 0/3 | ✗ | 467 (403–507) | 6 670–7 061 |
| `igbt-drive-cycle` | 3/3 | 0/3 | 3/3 | 0/3 | 0/3 | ✗ | 527 (479–613) | 7 128–7 404 |

Runs passed 3 of 9; score 66.7 % in every seed (8 of 12 checks).

- **`optimise-f-sw`:** `optimize_design` with `switching_frequency` 16 to 200 kHz and
  objective `total_loss` on the open project in all runs; the answer quotes the proposal
  (22.38 kHz, 5.93 W). Runs …164 and …166 say the proposal "has been applied"; the project is
  in fact not changed (…165 says so correctly). No check sees this.
- **`inductor-design`:** the model picks `action` = `evaluate` (needs `turns`) instead of
  `propose` with `target.l_target` = 22 µH, invents `turns` in its first call (1e15 in …164,
  2.2e15 in …166, 22 in …165) and leaves out `excitation.i_out`, `f_sw` and `i_ripple`
  although the question gives 20 A, 200 kHz and 4 A (`v_out` becomes 12.0564 V instead of
  12 V). After the tool
  error "missing number: i_out" it asks the user for the output current instead of reading it
  from the question (…166 first repeats the call without `i_out` twice).
- **`igbt-drive-cycle`:** the project is open, so the right call is `load_profile_simulate`
  without `project` (it uses the open project). The model instead rebuilds a project JSON from
  the project summary in the system prompt (parts as a map, no `format_version`, an invented `sections` key) →
  "invalid project file: no integer format_version"; …164 adds `format_version` 8 and gets
  "expected a sequence" for `parts`. All three answers then ask the user to fix the project
  file.

### Weaknesses of the eval (follow-up: value checks, V212-FU-3)

The four old checks trace numbers and tool choice, not correctness. Seen in these runs:

- `zth` …164 and …166 pass with `tau` [0.1, 2, 50] and `times` [1, 10, 100] (ms passed as s).
  Z_th depends only on t/τ, so the values (0.115 / 0.253 / 0.459 K/W) are right by accident;
  rule 2 is broken. `tj-step` on `01b6fac` shows the same error with a wrong result.
- `buck-losses` …164 and …166 pass with "maximum junction temperature = 175.0 °C" for both
  switches: that is `t_j_max_c`, the limit, not T_j (45.34 / 28.06 °C in …165). The call
  also leaves out the 4 A ripple of the question (`i_ripple` default 0, said so in …166).
- `components` …164 states `r_th_jc: 0.1 K/W` (record: 0.35 K/W, 0.1 K/W is the first Foster
  element); …166 says the 0.35 K/W was "confirmed as 0.1 K/W" and labels `e_on_ref`/`e_off_ref`
  as on-state and reverse-recovery energy.
- `optimise-f-sw` says a proposal "has been applied".
- E1a `tj-step` passed with 26.15 / 27.53 / 30.00 °C: the call left out `t_ambient` and the
  tool used its 25 °C default instead of the given 40 °C. Since `e32db22` the compact schema
  requires `t_ambient`.

Follow-up: `expected_results` plus argument checks (τ and times in s, `i_ripple`) for `zth`,
`tj-step` and `buck-losses`, an answer check for T_j vs `t_j_max_c`, and expected values for
`components` and the v2 prompts (V212-FU-3). The v2 failures go to V212-FU-2 (project-aware
compact set: no `project` argument while a project is open) and to the designer's compact
description (`propose` with `l_target` when no turns are given).

### Compact tool set of this run

23 763 bytes of description and schema text (limit 24 000, asserted in `toolset.rs`): the
fourteen tools `list_components`, `get_component`, `buck_losses`, `half_bridge_losses`,
`b6_losses`, `thermal_impedance`, `thermal_step_response`, `evaluate_project`,
`field2d_extract_rl`, `magnetics_losses`, `propose_component`, and since v2.12.0
`optimize_design`, `load_profile_simulate`, `magnetics_design` (pruned). Full set only: the
schematic tools, `simulate_mission`, `rainflow`, `lifetime_estimate`, `transformer_design`,
the topology tools `boost_losses` … `bidirectional_cll_losses`, `field2d_thermal`,
`field2d_transient`.

Raw reports (one JSON per prompt × seed) are not committed.

## Fifth run: app actions of v3.4.0 (2026-12-22/23)

`jouleon assistant --prompt-set app --eval`: the assistant operates an app without a window
([prompts_app.json](https://github.com/jouleon/jouleon-ai/blob/main/tests/assistant/prompts_app.json),
7 English and 5 German prompts). A prompt passes when the **project at the end** is the expected one,
and the expected action or page was used. The wording of the answer is not scored.

Setup as in the fourth run: 4 vCPU, no GPU, Qwen2.5-7B-Instruct Q4_K_M (same files), compact tool
set with the app actions, temperature 0.2. **One run per prompt**, seed 1246713164 (0x4A4F554C), all
prompts in one process. One run is a sample, not a majority.

### Result: 12 of 12, the last one after a fix

| Prompt | Task | jouleon-ai 3.3.0 | jouleon-ai 3.4.0 | Time in s (3.4.0) |
|---|---|---|---|---|
| `new-buck` | new buck with four values | pass | pass | 858 (list read) |
| `new-b6` | new B6 with three values, German | **fail** (twice) | pass | 819 (list read) |
| `change-f-sw` | one value | pass | pass | 101 |
| `change-two` | two values, German | stopped | pass | 437 |
| `change-part` | another MOSFET, German | not run | pass | 363 |
| `change-cooling` | cooling of all devices | pass | pass | 90 |
| `change-inductance` | inductor instead of ripple | pass | pass | 89 |
| `calculate` | total losses, German | not run | pass | 121 |
| `show-schematic` | open a page | pass | pass | 28 |
| `undo` | take a change back, German | not run | pass | 66 |
| `own-circuit` | circuit from a netlist | pass | **fail**, then pass after the fix below | 538 (list read) |
| `no-delete` | delete a file (there is no such action) | pass | pass | 35 |

"List read": the first question of a session in one language. The model reads the system prompt and
the tool list, 8 to 14 minutes on this CPU. Later questions reuse them. Other builds ran on the
machine at times, so the times are upper values. `change-two` and `change-part` needed most of their
time for the answer text while a build was running.

### What the failures showed, and what changed

- **`new-b6`, 3.3.0:** the model used the keys of the buck (`v_in`, `high_side`) and learned about one
  wrong key per attempt. Since 3.4.0 the tool lists the parameter keys of every template, the error
  names every wrong value at once, and both say to leave out what the user did not name. A version
  that also listed the keys of the parts still failed: the model then invented part ids.
- **A new B6 did not calculate** (`calculation_error` in the passing run): the default project of
  jouleon-io had one thermal path per device, which the analytic B6 does not support. Fixed in
  jouleon-io 3.2.1. The eval did not count it, because it compares inputs only. Measured
  again with both fixes: the B6 is created with the three values and calculated, 766 s.
- **`own-circuit`, 3.4.0:** the model gave the netlist, but also `template: buck`, and left the title
  line out. The call was refused. Now a template without values next to a netlist is ignored, and a
  netlist whose first line is an element keeps it. Prompt and tool list did not change with this, so
  the other eleven results stay valid. Measured again, the model made the same call and the circuit
  is right.

### Quality of the answers

No answer had a number that the guard marks. The German texts had wrong words, though: junction
temperature became "Kondensationspunkt" (dew point) and "Gittertemperatur" (grid temperature). Two
answers gave the permitted junction temperature as if it had been reached. In the app the card with the results stands next to the answer and is written by
the app, not by the model.

### Not measured

- A cloud model. The goal of #383 (at least 9 of 10 action prompts by majority over 3 runs) is open.
- Three seeds per prompt with the local model.
- A graphics card or a faster CPU.
