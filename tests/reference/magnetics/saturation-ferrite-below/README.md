# Below B_sat: example-ferrite at 100 °C, no warning

Status **`active`** (#170, v2.12.0). Derivation: [`../README.md`](../README.md#saturation-against-b_satt-and-structured-warnings-170-v2120).

As [`saturation-ferrite-above`](../saturation-ferrite-above/README.md) with b_dc = 0.18 T:

- b_max = 0.18 + 0.2 = **0.38 T** < B_sat(100 °C) = 0.39 T → no saturation warning; inside the
  fit range → `expect_warnings: []` (no warning at all, `warning_details` empty).
- P_core = 3·√0.2 W = **1.3416408 W**, rel 1e-9.

The margin 0.01 T is far above rounding, so no decision hangs on floating point.
Oracle: `oracle.py` (`../saturation_oracle.py`).
