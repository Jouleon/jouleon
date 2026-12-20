# Assistant example prompts

The Phase 6 milestone says: *the assistant answers the example prompts locally*. The prompts
live in [`crates/jouleon-ai/tests/assistant/prompts.json`](https://github.com/jouleon/jouleon-ai/blob/main/tests/assistant/prompts.json); `jouleon assistant
--eval` and `jouleon_ai::assistant::eval::run` score a backend against them.

| id | language | topic | expected tool(s) |
|---|---|---|---|
| `buck-losses` | en | synchronous buck losses and T_j | `buck_losses` or `buck_thermal` |
| `b6-losses` | de | B6 inverter conduction and switching losses | `b6_losses` |
| `tj-step` | en | junction temperature after a power step, explained | `thermal_step_response` |
| `zth` | de | thermal impedance Z_th(t) of a Foster network | `thermal_impedance` |
| `components` | en | library listing and one full record | `list_components`, `get_component` |
| `busbar-rl` | de | R and L per metre of a busbar (2D FEM) | `field2d_extract_rl` |
| `inductor-losses` | en | core (iGSE) and winding losses of an inductor | `magnetics_losses` |
| `project-eval` | de | evaluate an inline `.jouleon` project | `evaluate_project` |

The 2.0 prompts in
[`crates/jouleon-ai/tests/assistant/prompts_v2.json`](https://github.com/jouleon/jouleon-ai/blob/main/tests/assistant/prompts_v2.json)
(`--prompt-set v2`) ask about a project that is open (`project_file`):

| id | language | topic | expected tool(s) |
|---|---|---|---|
| `optimise-f-sw` | en | optimise f_sw of the open buck project for minimal loss | `optimize_design` |
| `inductor-design` | en | propose a 22 µH buck inductor on a library core | `magnetics_design` (`action`, `target`) |
| `igbt-drive-cycle` | en | IGBT temperature over the drive cycle of the open B6 project | `load_profile_simulate` |

All expected tools of both sets are in the compact tool set (`ToolSet::Compact`) for small
local models. The results of the 7B model are in [model-eval.md](model-eval.md).

## File format

```json
{
  "version": 1,
  "prompts": [
    {
      "id": "buck-losses",
      "language": "en",
      "topic": "free text",
      "prompt": "the user message",
      "expected_calls": [
        { "any_of": ["buck_losses", "buck_thermal"], "required_args": ["v_in", "v_out", "i_out", "f_sw"] }
      ],
      "expected_results": [
        { "tool": "magnetics_losses", "path": "/core/p_core_w", "value": 0.306310637, "rel_tol": 1e-6, "source": "reference case losses/igse-triangle" }
      ],
      "example_calls": [ { "name": "buck_losses", "arguments": { "v_in": 48 } } ],
      "project_file": "optional, name of a .jouleon file"
    }
  ]
}
```

- `expected_calls`: each entry must be matched by one executed call whose name is in `any_of`
  and whose arguments contain every key of `required_args`.
- `expected_results` (optional): values that some successful call of `tool` must return at the
  JSON pointer `path` (RFC 6901), within `rel_tol` relative to `|value|` (SI units, as the tool
  returns them). A segment `*` matches any array element (`/results/*/r_ohm_per_m`): some
  matched value must be within the tolerance. The values come from a reference case or a closed form, never from running the
  code under test; `source` says which (not read by the code). A prompt without the key has no
  `values` check.
- `example_calls`: one correct call sequence with full SI arguments. The scripted tests replay
  it; it also documents what a good call looks like.
- `project_file` (optional, used by the 2.0 prompts in
  `crates/jouleon-ai/tests/assistant/prompts_v2.json`): the project that is open in the app while
  the prompt is asked. The eval opens it for that prompt only (`EvalPrompt::project`). With
  `--prompts <file>` the name is read relative to the file's folder.

Expected results of the built-in prompts:

| prompt | tool, path | value | rel_tol | source |
|---|---|---|---|---|
| `busbar-rl` | `field2d_extract_rl`, `/results/*/r_ohm_per_m` | 8.6207e-4 Ω/m | 1e-2 | R'_dc = 1/(σ·A) = 1/(58 MS/m · 10 mm · 2 mm); the f = 0 point may be any entry of `results` (the tool keeps the caller's frequency order) |
| `inductor-losses` | `magnetics_losses`, `/core/p_core_w` | 0.306310637 W | 1e-6 | reference case `losses/igse-triangle` (same core and flux) |
| `inductor-losses` | `magnetics_losses`, `/winding/p_winding_w` | 1.2523 W | 1e-3 | R_dc,20·(1 + 0.00393/K · 60 K)·(I_dc² + ΔI²/12) = 0.01 Ω · 1.2358 · 101.33 A² |

The `values` check of `inductor-losses` catches a call with `core.flux.f` = 100 kHz instead of
200 kHz (0.112 W core loss), which passes the other four checks.

## Scoring

Each prompt runs in a fresh conversation in its own language and gets four checks, five with
`expected_results`:

1. **tool**: the expected tools were called;
2. **args**: every call passes the tool's input schema (unknown keys fail), carries the required
   keys, and the tool returned no error;
3. **nums**: the number guard flags no number in the answer (every number traceable to a tool
   result or the prompt);
4. **cite**: the answer quotes at least one number of a tool result;
5. **vals** (only with `expected_results`): every expected value came out of a successful call.

A prompt passes when it passes all its checks. The score is the fraction of passed checks over
all checks. A scripted perfect transcript scores 100 %
(`crates/jouleon-ai/tests/assistant_eval.rs`).

Each result also lists the executed calls with their arguments (`calls`, in the JSON report,
also for a turn that failed) and the longest prompt of the turn in tokens (`prompt_tokens_max`,
local backend only).

### Repeated runs

Local models sample with temperature 0.2 (`GenerateOptions::default`), so one run depends on
the sampler seed. `--runs N` asks every prompt N times with the seeds `--seed` + 0, 1, ...
(default base seed 0x4A4F554C = 1246713164, the local backend's own default seed;
`eval::run_repeated`). A prompt **passes by majority** when more than half of its runs pass
every check; the report gives per prompt k/N for every check and for the pass, the prompt runs
passed, and the score mean, minimum and maximum over the runs. The exit code is 0 only if every
prompt passes by majority. With one run the output is the single-run report as before.

## Running

```bash
jouleon assistant --model qwen2.5-1.5b-instruct-q4_k_m.gguf --eval  # needs the `local` feature
jouleon assistant --cloud --i-consent-to-cloud --eval              # needs the `cloud` feature and ANTHROPIC_API_KEY
# three seeds per prompt, majority scoring, JSON of all runs saved after every run
jouleon assistant --model <gguf> --eval --runs 3 --seed 0x4A4F554C --out eval.json
# the 2.0 prompts (each with its project open) in the compact set, or both sets
jouleon assistant --model <gguf> --eval --prompt-set v2 --runs 3
jouleon assistant --model <gguf> --eval --prompt-set all --tools full
```

Options of `--eval`: `--prompts <file>` or `--prompt-set v1|v2|all` (default v1), `--runs <N>`
(default 1), `--seed <u32>` (decimal or `0x` hex; outside `--eval` it sets the chat's sampler
seed), `--out <file>`, `--json` (report on stdout as JSON), `--lang en|de`.

The cloud run sends the prompts and tool results to the provider; it only starts with the
explicit consent flag.
