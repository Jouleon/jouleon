# Asynchronous boost in DCM (V23-CORE-02)

Status `active` (tool `evaluate_project`, study `boost` with a diode rectifier, mode 1).

**What it checks.** The DCM branch of the diode boost: the inductor L is fixed by the CCM ripple
(L = V_in·D_c/(ΔI·f_sw) = 11.25 µH); at I_out = 0.25 A the average inductor current
I_L = 1 A is below ΔI/2 = 2 A, so K = 2L/(R·T) is below K_crit = D_c(1 − D_c)² and the converter
is discontinuous. The duty follows from the DCM conversion ratio, not from the CCM duty, and the
switching loss has only the turn-off of Q at i_pk: Q turns on at 0 A (no E_on) and the diode
turns off at 0 A (no reverse recovery).

## Input

12 V → 48 V, I_out = 0.25 A, ΔI = 4 A, f_sw = 200 kHz; Q `example-si-100v` (as in
`topology/boost-12v-48v-5a-sync`), rectifier the diode of `example-igbt-1200v` (V_F0 = 0.9 V,
r_F = 6 mΩ, E_rec = 4 mJ at 150 A / 600 V, R_th,jc = 0.2 K/W), R_th,ca = 2 K/W, 40 °C.

## Derivation (Erickson & Maksimović, 3rd ed., ch. 5)

1. D_c = 0.75, L = 12·0.75/(4·200e3) = 11.25 µH, R = V_out/I_out = 192 Ω,
   K = 2·11.25e-6·200e3/192 = 0.0234375 < K_crit = 0.75·0.25² = 0.046875: DCM.
2. M = 4: D = √(K·M·(M − 1)) = √(0.0234375·12) = 0.530330 (from M = (1 + √(1 + 4D²/K))/2).
3. i_pk = V_in·D/(L·f_sw) = 12·0.53033/(11.25e-6·200e3) = 2.82843 A; diode conduction
   D_2 = D/(M − 1) = 0.176777.
4. Q: I_rms² = i_pk²·D/3 = 1.41421 A²; P_sw = 200 kHz·40 µJ·(2.82843/50)·(48/50) = 0.434446 W.
   Diode: I_avg = i_pk·D_2/2 = 0.25 A = I_out, I_rms² = i_pk²·D_2/3 = 0.471405 A²:
   P_c = 0.9·0.25 + 0.006·0.471405 = 0.227828 W, P_rec = 0.
5. T_j as in the CCM case (diode has no temperature coefficient: T_j = 40 + 2.2·P).

`oracle.py` computes the DCM duty from K and M (its own route, not the closed form
D = D_c·√(2·I_L/ΔI) of the implementation); the two agree.

## Tolerance

rel 1e-6 as in the CCM case; zero entries abs 1e-12 W.
