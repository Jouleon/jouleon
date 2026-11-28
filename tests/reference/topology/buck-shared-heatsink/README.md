# Buck on a shared heat sink (electro-thermal steady state)

Status **`pending`** (task P2-CORE-10): no `jouleon-ai` tool takes a buck on a shared heat sink
yet; `buck_thermal` and its input fields are a proposal. Until the tool exists, the case is
checked by `crates/jouleon-core/tests/buck_shared_heatsink.rs` (inputs and expected values
copied from this `case.json`) and by `oracle.py`.

## Setup

Electrical operating point as in [`../buck-48v-12v-20a-si`](../buck-48v-12v-20a-si/README.md):
V_in = 48 V, V_out = 12 V, I_out = 20 A, ΔI = 4 A (peak-to-peak), f_sw = 200 kHz. Both switches
are the generic example MOSFET `example-si-100v` **without temperature coefficient**
(`example-si-100v-tc0`, illustrative values, not a real part): R_DS(on) = 4 mΩ (α = 0),
E_on = 60 µJ and E_off = 40 µJ at 50 A / 50 V, scaled linearly in current and voltage.

```
junction HS ──R_jc,HS── case HS ──R_cs── ┐
                                          sink ──R_sa── ambient (40 °C)
junction LS ──R_jc,LS── case LS ──R_cs── ┘
```

| Path | R_th,jc (K/W) | R_th,cs (K/W) |
|------|---------------|---------------|
| high side | 0.4 | 0.2 |
| low side | 0.5 | 0.2 |

R_th,sa = 0.5 K/W.

## Derivation

1. **Duty and RMS currents** (Erickson & Maksimović, *Fundamentals of Power Electronics*,
   3rd ed., ch. 2 and app. A): D = 12/48 = 0.25, inductor mean square
   I² + ΔI²/12 = 400 + 16/12 = 401.3333 A².
   I_rms,HS² = D·401.3333 = 100.3333 A², I_rms,LS² = (1 − D)·401.3333 = 301.0 A².
2. **Conduction** (α = 0, so independent of T_j):
   P_c,HS = 0.004·100.3333 = 0.401333 W, P_c,LS = 0.004·301.0 = 1.204 W.
3. **Switching**: valley I_v = 20 − 2 = 18 A, peak I_p = 22 A, both > 0, so only the high side
   switches hard (E_on at I_v, E_off at I_p; low side ZVS on, turn-off into its body diode):
   P_sw,HS = 200e3·(60e-6·18 + 40e-6·22)/50·48/50 = 7.5264 W, P_sw,LS = 0.
4. **Losses**: P_HS = 7.927733 W, P_LS = 1.204 W, ΣP = 9.131733 W. Because no loss depends on
   T_j, the electro-thermal fixed point is reached in one step.
5. **Sink**: both branches end at the sink node, so it carries the whole loss:
   T_s = T_a + R_sa·ΣP = 40 + 0.5·9.131733 = 44.565867 °C.
6. **Branches** (series chains carrying only their own loss):
   T_case = T_s + R_cs·P, T_j = T_s + (R_jc + R_cs)·P.
   HS: T_j = 44.565867 + 0.6·7.927733 = 49.322507 °C, T_case = 46.151413 °C.
   LS: T_j = 44.565867 + 0.7·1.204 = 45.408667 °C, T_case = 44.806667 °C.
7. **Output power and efficiency**: P_out = V_out·I_out = 240 W,
   η = P_out/(P_out + ΣP) = 240/249.131733 = 0.963346 (switch losses only).

## Tolerance

rel 1e-9 (P_out 1e-12): closed form against a linear network solve and a fixed point that
converges in its first iteration; only rounding remains.

## Oracle

`oracle.py` computes the losses with the first-principles buck model of `../buck_oracle.py`
(numerical integration of the inductor current) and the temperatures by a nodal solve of the
5-unknown network (numpy), not by the series/parallel closed form above.
