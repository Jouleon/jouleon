# Flyback in CCM

Status **`active`** (tool `flyback_losses`, V23-AI-01; model V23-CORE-05, #237),
interface in [`../README.md`](../README.md). Oracle:
[`tests/oracle/v23_flyback.py`](../../../oracle/v23_flyback.py).

## Expected tool call

`flyback_losses` with `v_in` = 48 V, `v_out` = 12 V, `i_out` = 2 A, `n` = 2 (N_p/N_s),
`l_m` = 100 µH (primary), `l_lk` = 0, `v_clamp` = 60 V (unused for l_lk = 0, stub contract),
`f_sw` = 100 kHz, `switch_device` R_DS(on) = 20 mΩ, `rectifier_diode` V_F0 = 0.4 V,
r_F = 20 mΩ, `t_j` = 25 °C. Magnetizing current results `i_m_*` are referred to the primary.

## Model and source

Ideal flyback (Erickson & Maksimović, 3rd ed., ch. 6; their 1:n_E with n_E = 1/n):
volt-second balance on L_m: V_in·D = n·V_out·(1 − D), M = V_out/V_in = D/(n(1 − D)).
The switch carries i_m during D·T, the rectifier n·i_m during (1 − D)·T; charge balance:
I_out = n·(1 − D)·I_m.

## Derivation

1. D = n·V_out/(V_in + n·V_out) = 24/72 = **1/3**.
2. I_m = 2/(2·2/3) = **1.5 A** (`i_m_on_avg_a`: the mean over the on-time equals I_m, both
   ramps join valley and peak), ΔI_m = V_in·D·T/L_m = 48·3.333 µs/100 µH = 1.6 A:
   valley **0.7 A** > 0 (CCM), peak **2.3 A**. Mean square of the ramp 2.25 + 1.6²/12 = 2.463333 A².
3. Switch: I_avg = D·I_m = **0.5 A** (= P/V_in = 24/48), I_rms = √(D·2.463333) = **0.906152 A**,
   on at **0.7 A** (hard), off at **2.3 A**, blocking V_in + n·V_out = **72 V**, conduction
   0.821111·0.02 = **16.422 mW**.
4. Rectifier: I_avg = **2 A** = I_out, I_rms = n·√((1 − D)·2.463333) = **2.562984 A**, current at
   the start of conduction n·2.3 = **4.6 A**, at the end n·0.7 = **1.4 A** (CCM: hard
   turn-off of the diode), blocking V_out + V_in/n = **36 V**, conduction
   0.4·2 + 0.02·6.568889 = **0.931378 W**.
5. Clamp loss **0** (no leakage).

## Oracle route

i_m simulated on a 4·10⁵-point grid; D by bisection on periodicity, the level from the
simulated average output current; averages and RMS by quadrature; agreement 2e-5 (grid).

## Tolerance

`rel_tol` 1e-9 (closed form), `abs_tol` 1e-12 for the zero clamp loss.
