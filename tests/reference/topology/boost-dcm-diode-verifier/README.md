# Asynchronous boost (boost diode) in DCM

Status **`active`** (V23-AI-01; was pending) until V23-CORE-02 (#234) and V23-AI-01: proposed tool `boost_losses` with
the inductance `l` (H) instead of `i_ripple` (as `buck_losses` accepts `l`, see
`topology/buck-ripple-from-l`), and the rectifier as a diode `high_side_diode`
`{v_f0, r_f}`. The stub `BoostOperatingPoint` has `i_ripple` only; a DCM model needs L (or the
ripple at the boundary), so V23-CORE-02 has to add it (request in the V23-VER-02 report).
Oracle: [`tests/oracle/v23_boost.py`](../../../oracle/v23_boost.py).

## Expected tool call

`v_in` = 12 V, `v_out` = 48 V, `i_out` = 0.25 A, `l` = 11.25 µH, `f_sw` = 200 kHz,
`low_side_device` R_DS(on) = 4 mΩ, `high_side_diode` V_F0 = 0.45 V, r_F = 20 mΩ, `t_j` = 25 °C.
The diode drop is used for the conduction loss only, not for the duty (ideal waveforms).

## Model and source

Erickson & Maksimović, 3rd ed., ch. 5: with R = V_out/I_out and K = 2L/(R·T), the boost is in
DCM when K < K_crit(D) = D(1 − D)², and then M = (1 + √(1 + 4D²/K))/2, i.e.
D = √(K·M(M − 1)). The inductor current rises from 0 to I_pk = V_in·D·T/L, falls during
D₂·T = L·I_pk/(V_out − V_in) and stays 0 for the rest of the period.

## Derivation

1. R = 48/0.25 = 192 Ω, T = 5 µs, K = 2·11.25e-6/(192·5e-6) = 0.0234375.
   At the CCM duty 0.75, K_crit = 0.75·0.25² = 0.046875 > K: **DCM**.
2. M = 4: D = √(0.0234375·4·3) = √0.28125 = **0.530330**.
3. I_pk = 12·0.530330·5e-6/11.25e-6 = **2.828427 A** (= 2√2 A).
   D₂ = 2.828427·11.25e-6/(36·5e-6) = 0.176777.
4. Low side (triangle 0 → I_pk during D·T): I_avg = ½·I_pk·D = **0.75 A**,
   I_rms = I_pk·√(D/3) = **1.189207 A**, `i_on_a` = **0** (zero-current turn-on: the
   inductor current is 0 when the switch turns on), `i_off_a` = **2.828427 A**, conduction
   1.414214·0.004 = **5.656854 mW**.
5. Diode (I_pk → 0 during D₂·T): I_avg = ½·I_pk·D₂ = **0.25 A** = I_out (check),
   I_rms = I_pk·√(D₂/3) = **0.686589 A**, current at the start of conduction **2.828427 A**,
   at the end **0** (no reverse recovery), conduction 0.45·0.25 + 0.02·0.471405 = **0.121928 W**.
6. Input current ½·I_pk·(D + D₂) = **1 A**; power balance 12 W = 48·0.25 (oracle check).

## Oracle route

The DCM current (ramp up, ramp down while positive, zero) on a 10⁶-point grid; D by bisection
on the simulated average diode current = I_out; averages and RMS by quadrature; agreement 5e-5.

## Tolerance

`rel_tol` 1e-9; `abs_tol` 1e-9 A for the zero currents. Not model-independent beyond the ideal
waveform: a model that neglects DCM (uses D = 0.75) is off by 41 % in D.
