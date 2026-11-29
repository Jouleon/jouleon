# Steinmetz fit range: operating point inside, no warning

Status **`pending`** until BETA-CORE-01 (#146, scope 3) and BETA-AI-01 (#149). Companion cases:
[`steinmetz-fit-range-b-outside`](../steinmetz-fit-range-b-outside/),
[`steinmetz-fit-range-f-outside`](../steinmetz-fit-range-f-outside/). Shared interface and
derivation: [`../README.md`](../README.md#steinmetz-fit-range-warning-beta-core-01).

Sine flux, f = 100 kHz, B̂ = 0.1 T, inline Steinmetz k = 1.5 W/m³, α = 1.4, β = 2.5 with the
fit range f 20 … 500 kHz, B̂ 0.02 … 0.3 T (the values of `example-ferrite`), V_e = 3 cm³.

P_v = 1.5·(10⁵)^1.4·0.1^2.5 = 1.5·10⁷·0.0031623 = 47 434.16 W/m³, P_core = 0.1423025 W.
`expect_warnings: []`: the result's `warnings` must be empty (acceptance "absent inside").
Tolerance rel 1e-9 (two powers; the iGSE quadrature of the oracle agrees to 1e-12).
