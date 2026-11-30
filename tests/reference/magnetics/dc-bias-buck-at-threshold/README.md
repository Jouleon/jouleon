# DC bias at the threshold: buck inductor at I_out = ΔI/2

Status **`active`** (V1-CORE-01, #169; case V1-VER-01, #170). Derivation: [`../README.md`](../README.md#dc-bias-of-the-buck-inductor-v1-core-01).

Same converter and inductor as [`dc-bias-buck-above`](../dc-bias-buck-above/README.md), but
I_out = 2 A = ΔI/2.

- L = 11.25 µH, ΔB = 0.09 T as there.
- B_dc = 11.25e-6·2/(10·50e-6) = **0.045 T = ΔB/2**: 2·I_out/ΔI = 1, the flux just touches
  zero at the current valley. The threshold is strict (`|B_dc| > ΔB/2`), so **no** DC-bias
  warning.
- ΔI/2 = 2 A = I_out: on the CCM/DCM boundary, not beyond it (strict `ΔI/2 > I_out`), so no
  DCM warning either; no fit range given → `expect_warnings: []` (the result has no warning at
  all).
- P_core = **0.0515881 W**, identical to the 20 A case: the iGSE uses only ΔB, f and D.

Why this point: in a buck the ratio |B_dc|/(ΔB/2) = 2·I_out/ΔI is below 1 only in DCM
(I_out < ΔI/2), where the DCM warning fires anyway. So the CCM/DCM boundary is the only buck
operating point without any warning, and the strict DC-bias threshold coincides with it.

Arithmetic: i_out = 2, i_ripple = 4 and the factor 1/2 are exact binary numbers, so
B_dc = ΔB·I_out/ΔI and ΔB/2 are bit-identical in the core's form and the comparison is not
decided by rounding. An implementation that computes B_dc as L·I/(N·A_e) with L rounded could
land 1 ulp above ΔB/2 and warn here; that is a real change of the boundary behaviour and should
be decided, not hidden by moving this case.
