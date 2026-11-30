# Steinmetz fit range, asymmetric triangle: rise above f_max

Status **`active`** (P6-CORE-01, #163). Derivation: [`../README.md`](../README.md).

Inline example-ferrite values (k = 1.5 W/m³, α = 1.4, β = 2.5; fit 20 … 500 kHz,
B̂ 0.02 … 0.3 T), triangle f = 250 kHz, ΔB = 0.1 T, D = 0.2, V_e = 3 cm³.

- T = 4 µs; rise D·T = 0.8 µs → f_eq = 1/(2·0.8 µs) = **625 kHz** (above 500 kHz);
  fall 3.2 µs → f_eq = 1/(2·3.2 µs) = **156.25 kHz** (inside). B̂ = 0.05 T (inside).
  The fundamental 250 kHz is inside, so a check at f alone would miss the extrapolation.
- One warning: `expect_warnings: ["fit range", "frequency 625000 Hz"]`.
- P_v = k_i·0.1^2.5·(2.5·10⁵)^1.4·(0.2^(−0.4) + 0.8^(−0.4)) = 32 015.125 W/m³,
  P_core = 0.0960454 W (`oracle.py`).

Tolerances: see [`../README.md`](../README.md).
