# Buck 48 V → 12 V, 20 A, Si MOSFETs

Independent derivation of the expected values in `case.json`. Computed with the formulas below
(plain Python, not with Jouleon).

Parameters of `example-si-100v`: R_DS(on),25 = 4 mΩ, α = 0.007 1/K, E_on = 60 µJ and
E_off = 40 µJ at 50 A / 50 V, R_th,jc = 0.15 + 0.35 = 0.5 K/W. With R_th,ca = 2 K/W:
R_th,ja = 2.5 K/W, T_a = 40 °C.

1. Duty cycle D = V_out / V_in = 0.25.
2. RMS of the inductor current (DC + triangle): I_L,rms² = I² + ΔI²/12 = 400 + 16/12 = 401.333 A².
   High side I_rms² = D·I_L,rms² = 100.333 A², low side (1 − D)·I_L,rms² = 301.0 A².
3. High-side switching (hard turn-on at I − ΔI/2 = 18 A, turn-off at I + ΔI/2 = 22 A, linear scaling):
   P_sw = f_sw · (E_on·18/50 + E_off·22/50) · 48/50 = 200 kHz · 39.2 µJ · 0.96 = 7.5264 W.
   Low side switches at zero voltage: P_sw = 0.
4. Conduction with linear temperature coefficient: P_c(T) = P_c0·(1 + α(T − 25)), P_c0 = I_rms²·R_25.
   The fixed point T = T_a + R_th·(P_sw + P_c(T)) has the closed form
   T = (T_a + R_th·(P_sw + P_c0·(1 − 25α))) / (1 − R_th·P_c0·α).
   - High side: P_c0 = 0.40133 W → T_j = 60.0656 °C, P_c = 0.49984 W.
   - Low side: P_c0 = 1.204 W → T_j = 43.3976 °C, P_c = 1.35906 W.
5. Total 9.3853 W.

Tolerance 1e-6 relative for coupled values: the solver stops at a 1e-6 K temperature change.
