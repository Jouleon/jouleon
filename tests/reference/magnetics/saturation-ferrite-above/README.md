# Saturation above B_sat at the table end: example-ferrite at 100 °C

Status **`active`** (#170, v2.12.0). Derivation: [`../README.md`](../README.md#saturation-against-b_satt-and-structured-warnings-170-v2120).

Tool `magnetics_losses`, core `material: example-ferrite`, V_e = 5 cm³, t_core = 100 °C, sine
flux f = 100 kHz, B̂ = 0.2 T, b_dc = 0.2 T.

- Fit range of the library material: f = 100 kHz in 20 … 500 kHz, B̂ = 0.2 T in 0.02 … 0.3 T,
  no temperature bounds → no fit-range warning.
- b_max = |b_dc| + B̂ = 0.2 + 0.2 = **0.4 T**.
- B_sat(100 °C) = **0.39 T** (last table point of example-ferrite).
- 0.4 T > 0.39 T → `expect_warnings: ["saturates"]`, `/warning_details/0` =
  `{code: flux_density_above_saturation, b_max_t: 0.4, b_sat_t: 0.39}` (the only warning).
- P_core = 1.5·(10⁵)^1.4·0.2^2.5·5·10⁻⁶ W = 3·√0.2 W = **1.3416408 W** (b_dc not in it).

Tolerances: b_max_t, b_sat_t rel 1e-12 (0.2 + 0.2 is exact in binary floating point, B_sat is
the stored table value); P_core rel 1e-9. Oracle: `oracle.py` (`../saturation_oracle.py`).
