# Buck with zero ripple (ΔI = 0), GaN

Status `active` (tool `buck_losses`). Catalogue row `topology/buck-zero-ripple`.

**What it checks.** With a constant inductor current the switch RMS currents reduce to
I_rms,HS = I·√D and I_rms,LS = I·√(1 − D), and the high side turns on and off at the same
current I. A wrong RMS split (e.g. D instead of √D, or a ripple term that does not vanish) or a
wrong current in the switching-energy scaling shows up directly.

## Input

V_in = 400 V, V_out = 100 V, I = 5 A, ΔI = 0, f_sw = 100 kHz, T_a = 25 °C, two
`example-gan-650v` (generic example part, illustrative values) with R_th,ca = 5 K/W each.

Part data (from the built-in example library, restated as input): R_DS(on),25 = 50 mΩ,
α = 0.010 1/K, E_on = 15 µJ and E_off = 5 µJ at 15 A / 400 V, R_th,jc = 0.20 + 0.40 = 0.60 K/W,
so R_th,ja = 5.6 K/W.

## Derivation

Model assumptions: CCM, ideal inductor, D = V_out/V_in (lossless volt-second balance), switching
energies linear in current and voltage, low side commutates at zero voltage, linear R_DS(on)(T),
one independent thermal path per switch.

1. D = 100/400 = 0.25.
2. I_rms,HS² = D·I² = 6.25 A², I_rms,LS² = (1 − D)·I² = 18.75 A².
3. P_sw,HS = f_sw·(E_on + E_off)·(I/I_ref)·(V_in/V_ref) = 100 kHz · 20 µJ · (5/15) · 1 = 0.666667 W.
   P_sw,LS = 0.
4. Linear fixed point T = (T_a + R·(P_sw + P_c0·(1 − 25α)))/(1 − R·P_c0·α), P_c0 = I_rms²·R_25:
   - HS: P_c0 = 0.3125 W, loop gain k = 5.6·0.3125·0.01 = 0.0175,
     T_j = (25 + 5.6·(0.666667 + 0.3125·0.75))/0.9825 = 30.581001 °C, P_c = 0.329941 W.
   - LS: P_c0 = 0.9375 W, k = 0.0525, T_j = (25 + 5.6·0.703125)/0.9475 = 30.540897 °C,
     P_c = 0.989446 W.
5. Total = 1.986053 W.

`oracle.py` (shared model `../buck_oracle.py`) recomputes this with numerical integration of the
waveform and a root finder; full-precision values are in `case.json`.

## Tolerances

- `duty`: rel 1e-12, one division.
- switching: rel 1e-9, closed-form arithmetic.
- conduction, T_j, total: rel 1e-6. Jouleon stops the fixed point when the step is below 1e-6 K;
  with k ≤ 0.0525 the remaining error is ≤ k/(1 − k)·1e-6 K ≈ 6e-8 K, far below
  1e-6·30 °C = 3e-5 K. Same tolerance as `topology/buck-48v-12v-20a-si`.
