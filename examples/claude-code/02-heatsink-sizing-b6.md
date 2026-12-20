# 2. Heat-sink sizing for a B6 inverter

Project: [`projects/b6-shared-heatsink.jouleon`](projects/b6-shared-heatsink.jouleon), a B6
inverter 600 V DC link, 100 A peak, m = 0.9, cos φ = 0.85, 10 kHz, six `example-igbt-1200v`
IGBTs and six diodes on one heat sink, 40 °C ambient. Each IGBT has R_th,jc = 0.2 K/W, each
diode 0.35 K/W, every device R_th,cs = 0.05 K/W; the heat sink as given has
`r_sink_ambient` = 0.05 K/W.

Reference case: [`tests/reference/topology/b6-shared-heatsink`](../../tests/reference/topology/b6-shared-heatsink)
(same inverter and thermal network, closed form in its `README.md` and `oracle.py`).

## Prompt

```text
/mcp__jouleon__size_heatsink b6-shared-heatsink 100
```

The prompt asks for the largest `thermal.r_sink_ambient` (K/W) that keeps every `t_j_c` at or
below 100 °C, found by bisection over `evaluate_project` calls, until the passing and the
failing trial value differ by less than 2 %. In plain words:

```text
Find the largest heat-sink thermal resistance r_sink_ambient (K/W) for the project
b6-shared-heatsink so that no junction exceeds 100 °C. Evaluate every trial value with
evaluate_project; do not interpolate.
```

## Expected tool calls

1. `evaluate_project` with the project unchanged → highest `t_j_c` = 81.6724 °C (IGBTs) at
   0.05 K/W, so the limit holds with margin.
2. A failing upper value, then about six to eight `evaluate_project` calls, each with a copy of
   the project in which only `thermal.r_sink_ambient` changes.

The trial sequence is the model's choice. One possible run (start interval 0.05 … 0.2 K/W;
values from `evaluate_project`, highest `t_j_c` of the 12 devices):

| r_sink_ambient (K/W) | highest t_j_c (°C) | result |
| ---: | ---: | --- |
| 0.2 | 156.7510 | fail |
| 0.125 | 119.2117 | fail |
| 0.0875 | 100.4421 | fail |
| 0.06875 | 91.0572 | pass |
| 0.078125 | 95.7496 | pass |
| 0.0828125 | 98.0958 | pass |
| 0.08515625 | 99.2690 | pass |
| 0.086328125 | 99.8555 | pass |

## Expected answer

Largest confirmed passing value ≈ 0.0863 K/W (highest `t_j_c` 99.8555 °C, `t_sink_c`
83.2093 °C, `total_loss_w` 500.5239 W); smallest failing value tried 0.0875 K/W
(100.4421 °C). The exact numbers depend on the trial values the model picks; each reported
value must be one that `evaluate_project` returned.

## Check against the reference case

The device `example-igbt-1200v` has temperature-independent losses, so the losses do not
change with `r_sink_ambient` (`total_loss_w` stays 500.5239 W in every trial above). The
reference case `topology/b6-shared-heatsink` gives the losses and the thermal network
(`README.md` there): T_s = T_a + R_sa·P_total and T_j = T_s + (R_jc + R_cs)·P_device.

1. With the project unchanged (R_sa = 0.05 K/W) the answer must match `case.json`:

   | answer value | `case.json` path | expected |
   | --- | --- | ---: |
   | total_loss_w | `/total_w` | 500.5239 W |
   | t_sink_c | `/t_sink_c` | 65.0262 °C |
   | IGBT t_j_c | `/devices/0/t_j_c` | 81.6724 °C |
   | diode t_j_c | `/devices/6/t_j_c` | 71.7605 °C |
   | IGBT P_cond | `/devices/0/conduction_w` | 36.8759 W |
   | IGBT P_sw | `/devices/0/switching_w` | 29.7089 W |
   | diode P_cond | `/devices/6/conduction_w` | 8.3476 W |
   | diode P_rr | `/devices/6/switching_w` (`b6_thermal` calls it switching) | 8.4883 W |

   ```bash
   jouleon check tests/reference/topology/b6-shared-heatsink
   # PASS  topology/b6-shared-heatsink
   ```

2. The sizing limit by hand, from the reference values: the IGBT is the hottest device, so
   R_sa,max = (100 °C − 40 °C − 0.25 K/W · 66.5848 W) / 500.5239 W = 0.08662 K/W. The
   bisection result must bracket this value (0.0863 passes, 0.0875 fails). This check is for
   you, not for the model: the model reports evaluated trial values only.

To repeat one trial without Claude, change `r_sink_ambient` in a copy of the project file and
run `python ../jouleon-python/examples/evaluate_project.py <copy>` (script from
[jouleon-python](https://github.com/jouleon/jouleon-python), cloned next to this repo).
