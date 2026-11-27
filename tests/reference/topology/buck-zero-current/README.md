# Buck at no load (I = 0, ΔI = 0)

Status `active` (tool `buck_losses`). Limit case.

**What it checks.** At zero current every loss term is exactly zero (I_rms = 0, switched current
0), so both junctions sit at ambient. Catches offsets, a non-zero loss floor, NaN from 0/0, or a
fixed-point start that is not at ambient.

## Input

V_in = 48 V, V_out = 12 V, I = 0, ΔI = 0, f_sw = 200 kHz, T_a = 55 °C, two `example-si-100v`,
R_th,ca = 2 K/W.

## Derivation

D = 0.25 (still defined by the voltages). I_rms,HS = I_rms,LS = 0 → P_c = 0 at any temperature.
Turn-on and turn-off current 0 → P_sw,HS = f_sw·(E_on·0 + E_off·0)/I_ref·V_in/V_ref = 0.
T_j = T_a + R_th,ja·0 = 55 °C for both. Total = 0.

`efficiency_switches_only` is 0/0 here and is deliberately not checked (no meaningful value).

## Tolerances

Zero values: abs 1e-12 W (exact zero expected, floating-point slack only). T_j: abs 1e-9 K (the
fixed point starts at T_a and must stay there exactly). `duty`: rel 1e-12.
