# Saturation against an interpolated B_sat: example-ferrite at 62.5 °C

Status **`active`** (#170, v2.12.0). Derivation: [`../README.md`](../README.md#saturation-against-b_satt-and-structured-warnings-170-v2120).

As [`saturation-ferrite-above`](../saturation-ferrite-above/README.md) with t_core = 62.5 °C
and b_dc = 0.25 T:

- B_sat(62.5 °C) = 0.49 T + (0.39 T − 0.49 T)·(62.5 − 25)/(100 − 25) = 0.49 − 0.10·0.5 =
  **0.44 T** (linear interpolation in the example-ferrite table, half way between the points).
- b_max = 0.25 + 0.2 = **0.45 T** > 0.44 T → `expect_warnings: ["saturates"]`,
  `/warning_details/0` = `{code: flux_density_above_saturation, b_max_t: 0.45, b_sat_t: 0.44}`.
- No temperature bound in the material's fit range, f and B̂ inside → saturation is the only
  warning.
- P_core = 3·√0.2 W = **1.3416408 W**, rel 1e-9.

Tolerances: rel 1e-12 for b_max_t and b_sat_t (one addition, one interpolation; the
weight 0.5 is exact). The margin 0.01 T is far above rounding. Oracle: `oracle.py`.
