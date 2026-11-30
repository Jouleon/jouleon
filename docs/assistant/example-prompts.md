# Assistant example prompts

The Phase 6 milestone says: *the assistant answers the example prompts locally*. The prompts
live in [`tests/assistant/prompts.json`](../../tests/assistant/prompts.json); `jouleon assistant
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

All expected tools are in the compact tool set (`ToolSet::Compact`) for small local models.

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
      "example_calls": [ { "name": "buck_losses", "arguments": { "v_in": 48 } } ]
    }
  ]
}
```

- `expected_calls`: each entry must be matched by one executed call whose name is in `any_of`
  and whose arguments contain every key of `required_args`.
- `example_calls`: one correct call sequence with full SI arguments. The scripted tests replay
  it; it also documents what a good call looks like.

## Scoring

Each prompt runs in a fresh conversation in its own language and gets four checks:

1. **tool**: the expected tools were called;
2. **args**: every call passes the tool's input schema (unknown keys fail), carries the required
   keys, and the tool returned no error;
3. **nums**: the number guard flags no number in the answer (every number traceable to a tool
   result or the prompt);
4. **cite**: the answer quotes at least one number of a tool result.

The score is the fraction of passed checks. A scripted perfect transcript scores 100 %
(`crates/jouleon-ai/tests/assistant_eval.rs`).

## Running

```bash
jouleon assistant --model qwen2.5-3b-instruct-q4_k_m.gguf --eval    # needs the `local` feature
jouleon assistant --cloud --i-consent-to-cloud --eval              # needs the `cloud` feature and ANTHROPIC_API_KEY
```

The cloud run sends the prompts and tool results to the provider; it only starts with the
explicit consent flag.
