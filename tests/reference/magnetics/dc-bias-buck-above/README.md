# DC bias above the threshold: buck inductor at 20 A

Status **`active`** (V1-CORE-01, #169; case V1-VER-01, #170). Derivation: [`../README.md`](../README.md#dc-bias-of-the-buck-inductor-v1-core-01).

Buck 48 V → 12 V, I_out = 20 A, ΔI = 4 A, f_sw = 200 kHz; inductor N = 10, A_e = 50 mm²,
V_e = 3 cm³, inline Steinmetz core k = 1.5 W/m³, α = 1.4, β = 2.5 (values of the generic
`example-ferrite`, no fit range so that no fit-range warning appears).

- D = 12/48 = 0.25, L = (48 − 12)·0.25/(4 A·200 kHz) = **11.25 µH**.
- B_dc = L·I_out/(N·A_e) = 11.25e-6·20/(10·50e-6) = **0.45 T**.
- ΔB = L·ΔI/(N·A_e) = 11.25e-6·4/5e-4 = **0.09 T**, ΔB/2 = 0.045 T.
- |B_dc|/(ΔB/2) = 2·I_out/ΔI = 10 > 1: unipolar flux → `expect_warnings:
  ["core loss ignores DC bias"]`. ΔI/2 = 2 A < 20 A: CCM, no DCM warning.
- Core loss (iGSE triangle, B_dc not in it): P_v = k_i·0.09^2.5·(2·10⁵)^1.4·(0.25^(−0.4) +
  0.75^(−0.4)) = 17 196.03 W/m³, P_core = **0.0515881 W** (`oracle.py`), the same as in
  `examples/buck-inductor` and `dc-bias-buck-at-threshold`.

The tool returns the warning as text and, since v2.12.0 (#170), as `warning_details`
`{code: dc_bias_not_modelled, b_dc_t, delta_b_t}` (top level and in `inductor`): B_dc =
**0.45 T** and ΔB = **0.09 T** (peak to peak) are checked numerically there, rel 1e-12 (a few
products and quotients of exact inputs in the tool). Tolerance: P_core rel 1e-9 (closed-form
powers and Γ in k_i).
