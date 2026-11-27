# DC-DC half bridge with negative inductor current (boost mode)

Status **`pending`**: tool `half_bridge_losses` (proposal, the circuit, interface and model are in
`topology/half-bridge-dcdc-d05/README.md`).

**What it checks.** When power flows from the output side back to V_dc (average inductor current
I < 0), the hard switching moves from the high side to the low side, and the high side turns on
and off softly. This case is the exact mirror of `topology/buck-48v-12v-20a-si`. Swapping the
switches and i → −i maps the buck high side to the half-bridge low side, so the low-side switching
loss must equal the buck high-side switching loss of 7.5264 W.

## Input

V_dc = 48 V, V_out = 12 V, I = −20 A, ΔI = 4 A, f_sw = 200 kHz, T_a = 40 °C, two
`example-si-100v` (generic example part: R_25 = 4 mΩ, α = 0.007 1/K, E_on = 60 µJ, E_off = 40 µJ
at 50 A / 50 V, R_th,jc = 0.5 K/W), R_th,ca = 2 K/W, so R_th,ja = 2.5 K/W.

## Derivation

1. D = 12/48 = 0.25. The current still rises by ΔI during the on-time: I_v = −22 A at the HS
   turn-on and I_p = −18 A at the HS turn-off. The current never crosses zero.
2. I_L,rms² = 400 + 16/12 = 401.333 A². I_HS² = 100.333 A² (**I_rms,HS = 10.016653 A**) and
   I_LS² = 301.0 A² (**I_rms,LS = 17.349352 A**), the same values as in buck mode.
3. Switching, with both events at negative current:
   - End of on-time (I_p = −18 A): the current flows into the switch node. When the HS turns off,
     the current moves to the HS body diode, so the node stays at V_dc and there is no loss. The LS
     then turns on hard against V_dc and takes over 18 A: E_on(18 A).
   - End of off-time (I_v = −22 A): the LS turns off hard. The current charges the node up to V_dc
     into the HS body diode: E_off(22 A). The HS then turns on at zero voltage: 0.
   - P_sw,LS = 200 kHz·(60 µJ·18/50 + 40 µJ·22/50)·48/50 = 200e3·39.2e-6·0.96 = **7.5264 W**.
     This equals the buck-case high side. P_sw,HS = 0.
4. T_j (linear fixed point):
   - HS: P_c0 = 100.333·0.004 = 0.401333 W, k = 2.5·0.401333·0.007 = 0.0070233,
     T_j = (40 + 2.5·0.401333·0.825)/(1 − k) = 40.827750/0.992977 = 41.116525 °C,
     P_c = 0.446610 W.
   - LS: P_c0 = 1.204 W, k = 0.02107, T_j = (40 + 2.5·(7.5264 + 1.204·0.825))/0.97893
     = 61.299300/0.97893 = 62.618624 °C, P_c = 1.521050 W.
5. Total = 0.446610 + 1.521050 + 7.5264 = 9.494060 W.

`oracle.py` computes this with the shared model `../half_bridge_oracle.py`, using numerical
integration and a root finder.

## Tolerances

As in `topology/half-bridge-dcdc-d05`:
- `duty` and `i_rms_a`: rel 1e-12.
- LS switching: rel 1e-9. HS switching: abs 1e-12 W (exact zero).
- Coupled values: rel 1e-6 (fixed-point stop 1e-6 K, k ≤ 0.021).
