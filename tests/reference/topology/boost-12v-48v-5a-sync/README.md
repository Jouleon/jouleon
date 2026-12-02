# Synchronous boost, CCM (V23-CORE-02)

Status `active` (tool `evaluate_project`, study `boost`, simulation mode 1).

**What it checks.** The CCM currents of the boost (D = 1 − V_in/V_out, I_L = I_out/(1 − D),
I_L,rms² = I_L² + ΔI²/12, split D : 1 − D between Q and the rectifier) and the switching rule of
the boost leg: Q turns on at the valley and off at the peak, hard, with the energies scaled at
V_out (the commutated rail); the synchronous rectifier turns on at zero voltage (its body diode
conducts) and turns off hard only for a negative valley current, so it has no switching loss here.

## Input

12 V → 48 V, I_out = 5 A, ΔI = 4 A, f_sw = 200 kHz, both switches `example-si-100v`
(R_DS(on),25 = 4 mΩ, α = 0.007 1/K, E_on = 60 µJ, E_off = 40 µJ at 50 A / 50 V,
R_th,jc = 0.5 K/W), R_th,ca = 2 K/W each, T_a = 40 °C. The project is the registry default of
the boost template (`template_default_project(Boost)`).

## Derivation (Erickson & Maksimović, 3rd ed., ch. 2)

1. D = 1 − 12/48 = 0.75, I_L = 5/0.25 = 20 A, valley 18 A, peak 22 A.
2. I_L,rms² = 400 + 16/12 = 401.3333 A²; Q: 0.75·401.3333, rectifier: 0.25·401.3333 A².
3. P_sw,Q = 200 kHz·(60 µJ·18 + 40 µJ·22)/50 A·(48/50) = 7.5264 W; P_sw,rect = 0.
4. Conduction P_c(T) = I²_rms·R_DS(on)(T); T_j = T_a + R_th,ja·P is linear in T and solved in
   closed form: T = (T_a + R·(P_sw + P_c0·(1 − 25α)))/(1 − R·P_c0·α) with P_c0 = I²_rms·R_25
   and R = 2.5 K/W: T_j,rect = 41.1165 °C, T_j,Q = 62.6186 °C; total 9.49406 W.
5. η = P_out/(P_out + P_loss), P_out = 48 V · 5 A = 240 W.

`oracle.py` (via `../boost_oracle.py`, standard library only) computes these values without
Jouleon.

## Tolerance

rel 1e-6: closed forms agree to rounding, the T_j fixed point stops at 1e-6 K. Zero entries
abs 1e-12 W.
