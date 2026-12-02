# Flyback in DCM

Status **`active`** (V23-AI-01; was pending) until V23-CORE-05 (#237) and V23-AI-01 (proposed tool `flyback_losses`,
[`../README.md`](../README.md)). Oracle: [`tests/oracle/v23_flyback.py`](../../../oracle/v23_flyback.py).

## Expected tool call

As `flyback-ccm` with `i_out` = 0.5 A (6 W). The mode follows from L_m and the load (stub:
"CCM or DCM follows from it").

## Model and source

Erickson & Maksimović, 3rd ed., ch. 5/6: the magnetizing energy ½·L_m·I_pk² stored each
period is delivered to the output, P·T = ½·L_m·I_pk², I_pk = V_in·D·T/L_m, M = D/√K with
K = 2·L_m/(R·T); DCM while K < K_crit = n²(1 − D)² (n = N_p/N_s; boundary where the CCM valley
reaches 0).

## Derivation

1. I_pk = √(2·6·10 µs/100 µH) = √1.2 = **1.095445 A**; D = L_m·I_pk/(V_in·T) = **0.228218**.
2. Reset time L_m·I_pk/(n·V_out) = 4.564355 µs; t_on + t_reset = 6.85 µs < 10 µs: DCM.
   Check: R = 24 Ω, K = 2·100e-6/(24·10e-6) = 0.833333, D/√K = 0.25 = M; K_crit at the CCM
   duty 1/3: 4·(2/3)² = 1.78 > K.
3. Switch (triangle 0 → I_pk): I_avg = ½·I_pk·D = **0.125 A**, I_rms = I_pk·√(D/3) =
   **0.302138 A**, on at **0** (zero current), off at **1.095445 A**, blocking **72 V**,
   conduction 1.2·0.228218/3·0.02 = **1.825742 mW**.
4. Rectifier (triangle n·I_pk = 2.190890 A → 0 over the reset): I_avg = **0.5 A**, I_rms =
   2.190890·√(0.456435/3) = **0.854574 A**, current at the start **2.190890 A**, at the end
   **0** (no reverse recovery in DCM), blocking **36 V**, conduction
   0.4·0.5 + 0.02·0.730297 = **0.214606 W**. Clamp loss **0**.

## Tolerance

`rel_tol` 1e-9, `abs_tol` 1e-9 A for the zero currents (closed form; oracle route as in
`flyback-ccm`, agreement 2e-5).
