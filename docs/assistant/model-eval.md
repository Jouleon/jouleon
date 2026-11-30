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

## Suggested follow-ups (not done here)

1. Treat a final answer that starts with `Tool result:` without a preceding tool call as a
   guard violation (both models fake tool output this way).
2. Retry once with a hint when a tool returns a missing-argument error the model could fill
   from the prompt (`busbar-rl`, `inductor-losses`).
3. Add a repetition stop / lower `max_tokens` for the local backend (1.5B `zth` loop).
4. Make `--lang` with `--eval` an error or document that the prompt's language wins.
5. Evaluate Phi-3-mini; re-run on a typical desktop CPU to give realistic latency.
