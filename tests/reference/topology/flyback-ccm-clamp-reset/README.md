# Flyback in CCM with leakage reset and turn-on commutation

Status **`active`** (v2.11.0, issue #246): tool `flyback_losses`. The core model is exact in CCM
for the ideal circuit since v2.11.0 (module docs of `jouleon_core::topology::flyback`); before,
the leakage reset t_r and the turn-on commutation t_c were neglected in the charge balance.
Core test: `flyback_ccm_clamp_reset_reference` and the mode-3 cross-check
`flyback_ccm_clamp_reset_mode3` in `crates/jouleon-core/tests/flyback_push_pull.rs`.

## Expected tool call

As `flyback-dcm-rcd-clamp` with `i_out` = 4 A (CCM): 48 V → 12 V, n = 2, L_m = 100 µH,
L_lk = 1 µH (primary), V_cl = 60 V (clamp capacitor between the input rail and the drain),
100 kHz, T_j = 25 °C.

## Model (ideal circuit, four linear intervals)

V_r = n·V_out = 24 V, k = L_m/(L_m + L_lk), T = 10 µs.

- A, switch on, rectifier off: i_p = i_m rises from I_min to I_pk at V_in/(L_m + L_lk) during
  D_eff·T.
- B, reset: switch off, clamp and rectifier on; L_m sees −V_r, L_lk sees −(V_cl − V_r); i_p falls
  from I_pk to 0 during t_r = L_lk·I_pk/(V_cl − V_r).
- C: clamp off, the rectifier carries n·i_m.
- D, turn-on commutation: switch on, rectifier still on; L_lk sees V_in + V_r; i_p rises from 0
  to I_min during t_c = L_lk·I_min/(V_in + V_r).

i_m falls at V_r/L_m during B, C and D. Volt-seconds on L_m: D_eff = V_r/(k·V_in + V_r),
ΔI = V_in·D_eff·T/(L_m + L_lk), gate duty D = D_eff + t_c/T. Output charge (secondary
n·(i_m − i_p)): I_out/n = I_mid·(1 − D_eff) − a_r·I_pk² − a_c·I_min² with
a_r = L_lk/(2T(V_cl − V_r)), a_c = L_lk/(2T(V_in + V_r)), I_pk,min = I_mid ± ΔI/2, a quadratic in
I_mid (smaller root). The clamp absorbs V_cl·½·I_pk·t_r per period; the source current is the
switch current (the clamp current returns to the input rail), so V_in·I_sw,avg = P_out + P_cl.

## Hand numbers

1. D_eff = 24/(48·100/101 + 24) = **0.335548173**, ΔI = **1.594684385 A**.
2. a_r = 1.388889e-3 A⁻¹, a_c = 6.944444e-4 A⁻¹; I_mid = **3.046164192 A**,
   I_min = **2.248821999 A**, I_pk = **3.843506384 A**.
3. t_r = **106.7641 ns**, t_c = **31.2336 ns**, D = **0.338671537**,
   I_on = I_min + 24·t_c/L_m = **2.256318072 A** (magnetizing current at the turn-on).
4. P_cl = 100 kHz·½·1 µH·I_pk²·60/36 = **1.231045111 W**; I_sw,avg = (½·I_min·t_c +
   I_mid·D_eff·T)/T = **1.025646773 A**, P_in = 48·I_sw,avg = **49.231045111 W** = 48 W + P_cl.
5. Switch I_rms = √((I_min²·t_c/3 + (I_min² + I_min·I_pk + I_pk²)/3·D_eff·T)/T) =
   **1.786047153 A**, on at 0, off at I_pk, blocking 108 V; conduction 0.02 Ω·I_rms² =
   **63.79929 mW**; turn-off 40 µJ·(I_pk/50 A)·(108 V/50 V)·100 kHz = 0.664158 W; turn-on at I_min against 72 V with the
   part 0.140125 that the leakage leaves (derivation in
   [`../flyback-ccm-recovery-c-oss`](../flyback-ccm-recovery-c-oss/)): 60 µJ·(I_min/50 A)·(72 V/50 V)·0.140125·100 kHz =
   0.054452 W; together **0.718610 W**.
6. Rectifier (×n): 0 → n·(I_pk − 24·t_r/L_m) over t_r, → n·I_on over (1 − D)·T − t_r, → 0 over
   t_c: I_avg = **4 A** = I_out (check), I_rms = **4.976341109 A**, blocking 36 V, conduction
   0.4·4 + 0.02·I_rms² = **2.095279 W**.

Until jouleon-core 4.0.0 the turn-on energy was missing (0.664158 W), because the ideal switch turns on at zero current.

The values in `case.json` carry the full double-precision closed form (rel 1e-9).

Old model (reset and commutation neglected): I_pk = 3.807342 A, P_cl = 1.207988 W, and
P_in − P_out was 0.48 W instead of P_cl (issue #246).

## Mode 3

The `FlybackTemplate` with ideal devices (r_on = 0, V_F = 0) and C_out = 1 mF reproduces P_cl,
I_pk, the switch RMS and mean and the rectifier RMS within 0.3 % (ε share of the leakage on the
secondary, output ripple).
