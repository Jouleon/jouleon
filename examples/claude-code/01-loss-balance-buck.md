# 1. Loss balance of a buck project

Project: [`projects/buck-48v-12v-20a.jouleon`](projects/buck-48v-12v-20a.jouleon), a synchronous
buck 48 V → 12 V, 20 A, 4 A peak-to-peak ripple, 200 kHz, high and low side
`example-si-100v`, each with 2 K/W case-to-ambient, 40 °C ambient.

Reference case: [`tests/reference/topology/buck-48v-12v-20a-si`](../../tests/reference/topology/buck-48v-12v-20a-si)
(same operating point, closed-form derivation in its `README.md`).

## Prompt

With the MCP prompt (the project file is attached as a resource):

```text
/mcp__jouleon__loss_balance buck-48v-12v-20a
```

or in plain words:

```text
Make a loss balance of the Jouleon project buck-48v-12v-20a: per device conduction,
switching and reverse-recovery losses and the junction temperature, then total loss,
efficiency and heat-sink temperature.
```

## Expected tool calls

1. `validate_project` with `project` = the JSON of the file →
   `{"ok": true, "format_version": 3, "name": "Buck 48→12 V, 20 A (reference case buck-48v-12v-20a-si)"}`
2. `evaluate_project` with the same `project` (or a read of the resource
   `jouleon://project/buck-48v-12v-20a/result`, which runs the same tool).

No other tool is needed; the model should not add sums or percentages of its own.

## Expected answer

The values returned by `evaluate_project` (run with `jouleon` from this branch, rounded here
to 4 decimals for display):

| part | P_cond (W) | P_sw (W) | P_rr (W) | T_j (°C) |
| --- | ---: | ---: | ---: | ---: |
| high_side | 0.4998 | 7.5264 | 0.0000 | 60.0656 |
| low_side | 1.3591 | 0.0000 | 0.0000 | 43.3976 |

`total_loss_w` = 9.3853 W, `efficiency` = 0.962366 (semiconductors only), `t_sink_c` = n/a
(per-device thermal paths, the tool returns `null`). Largest loss and highest T_j: `high_side`.

Without Claude, the same table:

```bash
python ../jouleon-python/examples/evaluate_project.py examples/claude-code/projects/buck-48v-12v-20a.jouleon
```

## Check against the reference case

`tests/reference/topology/buck-48v-12v-20a-si/case.json` runs `buck_losses` at the same
operating point. Compare:

| answer value | `case.json` path | expected | tolerance |
| --- | --- | ---: | --- |
| high_side P_sw | `/high_side/switching_w` | 7.5264 W | rel 1e-9 |
| high_side P_cond | `/high_side/conduction_w` | 0.499844 W | rel 1e-6 |
| high_side T_j | `/high_side/t_j_c` | 60.0656 °C | rel 1e-6 |
| low_side P_cond | `/low_side/conduction_w` | 1.359055 W | rel 1e-6 |
| low_side T_j | `/low_side/t_j_c` | 43.3976 °C | rel 1e-6 |
| total_loss_w | `/total_w` | 9.385300 W | rel 1e-6 |

```bash
jouleon check tests/reference/topology/buck-48v-12v-20a-si
# PASS  topology/buck-48v-12v-20a-si
```

If a number in Claude's answer differs from the tool result beyond display rounding, the model
did not copy the tool output; ask it to quote the tool result.
