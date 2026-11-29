# Steinmetz fit range: f just above the fit, warning

Status **`pending`** (BETA-CORE-01 #146 scope 3, BETA-AI-01 #149). Interface and derivation:
[`../README.md`](../README.md#steinmetz-fit-range-warning-beta-core-01).

Inline Steinmetz k = 1.5 W/m³, α = 1.4, β = 2.5 with fit range f 20 … 500 kHz, B̂ 0.02 … 0.3 T
(proposed input `core.fit_range`), sine flux, **f = 600 kHz** (20 % above f_max), B̂ = 0.05 T
(inside), V_e = 3 cm³.

P_v = 1.5·(6·10⁵)^1.4·0.05^2.5 = 103 021.54 W/m³, P_core = 0.3090646 W. Value returned plus a
fit-range warning (`expect_warnings: ["fit range"]`). Tolerance rel 1e-9.
