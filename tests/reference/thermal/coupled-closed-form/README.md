# Electro-thermal fixed point with linear temperature coefficient

Status `active` (tool `buck_losses`, low side). Catalogue row `thermal/coupled-closed-form`.

**What it checks.** The fixed point T = T_a + R·P(T) with P(T) = P_c0·(1 + α·(T − 25 °C)) and a
strong coupling (loop gain k = R·P_c0·α = 0.4032, so the temperature rise is 1/(1 − k) = 1.68×
the uncoupled one). The low side of the buck is used because its loss is pure conduction loss:
the closed form T = (T_a + R·P_c0·(1 − 25α))/(1 − R·P_c0·α) applies unchanged. When a dedicated
thermal tool exists, a copy of this case can run through it.

## Input

Buck 48 V → 12 V, I = 40 A, ΔI = 0, f_sw = 20 kHz, T_a = 25 °C, two `example-si-100v`
(R_DS(on),25 = 4 mΩ, α = 0.007 1/K, R_th,jc = 0.5 K/W), R_th,ca = 11.5 K/W → R = 12 K/W.
Only low-side values are checked.

## Derivation

- D = 0.25, I_rms,LS² = 0.75·1600 = 1200 A², P_c0 = 1200·0.004 = 4.8 W.
- k = 12·4.8·0.007 = 0.4032.
- T = (25 + 12·4.8·(1 − 0.175))/(1 − 0.4032) = (25 + 47.52)/0.5968 = **121.514745 °C**.
- P_c = 4.8·(1 + 0.007·96.514745) = **8.042895 W**. Check: 25 + 12·8.042895 = 121.514745 °C.
- Low-side switching loss 0.

## Tolerances

rel 1e-7 for T_j and P_c. Jouleon stops the iteration when a step is below 1e-6 K. With
contraction k the remaining error is ≤ k/(1 − k)·1e-6 K = 6.8e-7 K; 10× the stop criterion is
1e-5 K ≈ 8e-8 relative at 121.5 °C, rounded up to 1e-7 (1.2e-5 K). Observed at the time of
writing (temporary probe, not committed): Jouleon 121.51474480651788 °C, deviation 5.0e-7 K
(4.1e-9 relative), consistent with the bound.
