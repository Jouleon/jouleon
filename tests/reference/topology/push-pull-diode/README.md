# Push-pull with centre-tapped diode rectifier (template defaults)

Status **`active`** (V23-AI-01; was pending) until V23-CORE-05 (#237) and V23-AI-01: proposed tool `push_pull_losses`,
interface in [`../README.md`](../README.md). Oracle:
[`tests/oracle/v23_push_pull.py`](../../../oracle/v23_push_pull.py).

## Expected tool call

`push_pull_losses` with `v_in` = 24 V, `v_out` = 12 V, `i_out` = 10 A, `n` = 1.5 (one primary
half over one secondary half, N_p/N_s), `i_ripple` = 2 A (output inductor), `f_sw` = 100 kHz
(each switch switches once per period), `switches_device` R_DS(on) = 10 mΩ,
`rectifier_diode` V_F0 = 0.4 V, r_F = 10 mΩ, `t_j` = 25 °C. Positions `switches/a`, `/b` and
`rectifier/a`, `/b`; `duty` is the on-time of one switch per period (0 ≤ D ≤ ½).

## Model and source

Centre-tapped primary and secondary, L_m = ∞, no leakage, V_out constant (Erickson &
Maksimović, 3rd ed., ch. 6: M = 2·n_E·D with n_E = N_s/N_p, here V_out = 2·D·V_in/n).
The output inductor sees V_in/n − V_out while either switch is on and −V_out while both are
off, twice per period. While both switches are off the two secondary halves share the output
current equally (ampere-turn balance with zero primary current). Each switch blocks 2·V_in,
each rectifier half 2·V_in/n.

## Derivation

1. D = n·V_out/(2·V_in) = 18/48 = **0.375**; I_in = 2·D·I_out/n = **5 A** (= 120 W/24 V).
2. Output current triangle 9 A ↔ 11 A; mean square 100 + 4/12 = 100.333 A².
3. Switch a (on during D·T, carries i_o/n): I_avg = D·I_out/n = **2.5 A**,
   I_rms = √(D·100.333)/n = **4.089281 A**, on at 9/1.5 = **6 A**, off at 11/1.5 =
   **7.333333 A** (hard), blocking **48 V**, conduction 0.375·100.333/2.25·0.01 = **0.167222 W**.
4. Rectifier half a: full i_o while switch a is on (D·T), i_o/2 during both freewheeling
   intervals ((1 − 2D)·T), 0 while switch b is on: I_avg = I_out/2 = **5 A**,
   I_rms² = 100.333·(D/2 + ¼) = 43.895833 A², **I_rms = 6.625393 A**. It starts conducting
   when switch b turns off, at i_pk/2 = **5.5 A**, and turns off when switch b turns on, at
   i_v/2 = **4.5 A**. Blocking **32 V**, conduction 0.4·5 + 0.01·43.8958 = **2.438958 W**.

## Oracle route

The output-inductor current on a 4·10⁵-point grid with exact on-time overlap per cell, D by
bisection on periodicity, L from the ripple, level from ⟨i_o⟩ = I_out, switch and rectifier
currents assembled from the switching pattern and integrated; agreement 2e-5.

## Tolerance

`rel_tol` 1e-9 (closed form).
