# Buck at the switching-energy datasheet point, SiC, D = 0.5

Status `active` (tool `buck_losses`).

**What it checks.** (1) At the datasheet test point (I = I_ref, V = V_ref) the linear scaling
must return the datasheet energies unchanged: P_sw = f_sw·(E_on + E_off), a value with no
model freedom. (2) At D = 0.5 both switches carry the same RMS current, so their conduction
losses may differ only through their junction temperatures (the high side is hotter because it
also carries the switching loss).

## Input

V_in = 800 V, V_out = 400 V, I = 40 A, ΔI = 0, f_sw = 20 kHz, T_a = 25 °C, two
`example-sic-1200v` (generic example part) with R_th,ca = 1 K/W each.

Part data: R_DS(on),25 = 25 mΩ, α = 0.004 1/K, E_on = 500 µJ and E_off = 150 µJ at 40 A / 800 V,
R_th,jc = 0.10 + 0.25 = 0.35 K/W, R_th,ja = 1.35 K/W.

## Derivation

Assumptions as in `topology/buck-zero-ripple`.

1. D = 0.5. I_rms,HS² = I_rms,LS² = 0.5·1600 = 800 A², P_c0 = 800·0.025 = 20 W for both.
2. ΔI = 0, so turn-on and turn-off happen at 40 A = I_ref and V_in = 800 V = V_ref:
   P_sw,HS = 20 kHz·(500 + 150) µJ = **13 W** exactly. P_sw,LS = 0.
3. Loop gain k = 1.35·20·0.004 = 0.108 for both switches.
   - HS: T_j = (25 + 1.35·(13 + 20·0.9))/0.892 = 66.85/0.892 = 74.943946 °C,
     P_c = 20·(1 + 0.004·49.943946) = 23.995516 W.
   - LS: T_j = (25 + 1.35·18)/0.892 = 49.3/0.892 = 55.269058 °C, P_c = 22.421525 W.
4. Total = 23.995516 + 13 + 22.421525 = 59.417040 W.

Check of the D = 0.5 symmetry: P_c,HS/P_c,LS = (1 + α(T_HS − 25))/(1 + α(T_LS − 25)) =
1.199776/1.121076 = 1.0702 = 23.995516/22.421525.

## Tolerances

`duty` rel 1e-12; switching rel 1e-9 (closed-form arithmetic, here even exact); coupled values
rel 1e-6: fixed-point stop at 1e-6 K, error ≤ k/(1 − k)·1e-6 K = 1.2e-7 K ≪ 1e-6·55 °C.
