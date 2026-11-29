# Steinmetz fit range: B̂ just above the fit, warning

Status **`pending`** (BETA-CORE-01 #146 scope 3, BETA-AI-01 #149). Interface and derivation:
[`../README.md`](../README.md#steinmetz-fit-range-warning-beta-core-01).

Library material `example-ferrite` (proposed input `core.material`; generic example values,
k = 1.5 W/m³, α = 1.4, β = 2.5, fit f 20 … 500 kHz, B̂ 0.02 … 0.3 T), sine flux, f = 100 kHz,
**B̂ = 0.35 T** (17 % above B̂_max), V_e = 3 cm³.

P_v = 1.5·(10⁵)^1.4·0.35^2.5 = 1.5·10⁷·0.072472 = 1 087 079.66 W/m³, P_core = 3.261239 W.
The value is still returned (no silent clamping, no error) and `warnings` contains a fit-range
entry (`expect_warnings: ["fit range"]`). Tolerance rel 1e-9.
