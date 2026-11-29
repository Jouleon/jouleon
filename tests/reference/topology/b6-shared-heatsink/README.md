# B6 inverter on a shared heat sink (electro-thermal steady state)

Status **`active`** (task P1-AI-04, tool `b6_thermal`).

## Setup

Electrical operating point and device exactly as in [`../b6-spwm-igbt`](../b6-spwm-igbt/README.md):
V_dc = 600 V, Î = 100 A, m = 0.9, cos φ = 0.85, f_sw = 10 kHz, generic example IGBT/diode
with linear on-state characteristics, linearly scaled switching energies and **no temperature
coefficient**. All 6 IGBTs and 6 diodes sit on one heat sink:

```
junction k ──R_th,jc── case k ──R_th,cs── sink ──R_th,sa── ambient (40 °C)
```

| Path | R_th,jc (K/W) | R_th,cs (K/W) |
|------|---------------|---------------|
| each IGBT | 0.20 | 0.05 |
| each diode | 0.35 | 0.05 |

R_th,sa = 0.05 K/W.

## Derivation

1. Because the device has no temperature coefficient, every loss is independent of T_j, so the
   electro-thermal fixed point is reached in one step and the losses equal those of
   `b6-spwm-igbt` (application-note formulas, Graovac/Pürschel; Wintrich et al., *Application
   Manual Power Semiconductors*, 2nd ed., §3.3):
   P_T = 36.8759 + 29.7089 = 66.5848 W per IGBT, P_D = 8.3476 + 8.4883 = 16.8358 W per diode,
   P_total = 6·(P_T + P_D) = 500.5239 W.
2. All device branches end at the common sink node, so the sink carries the whole loss:
   T_s = T_a + R_th,sa·P_total = 40 + 0.05·500.5239 = 65.0262 °C.
3. Each branch is a series chain carrying only its own device loss:
   T_case = T_s + R_th,cs·P, T_j = T_s + (R_th,jc + R_th,cs)·P.
   IGBT: T_j = 65.0262 + 0.25·66.5848 = 81.6724 °C, T_case = 68.3554 °C.
   Diode: T_j = 65.0262 + 0.40·16.8358 = 71.7605 °C, T_case = 65.8680 °C.

By symmetry all six IGBTs (and all six diodes) have the same temperatures; the case checks
the first and last device of each class.

Loss fields per device: IGBTs `switching_w` (E_on + E_off) and `reverse_recovery_w` = 0; diodes
`reverse_recovery_w` (E_rec). The case reads the diode recovery loss under `reverse_recovery_w`;
the deprecated diode alias `switching_w` (removed after one release, P4-AI-01, #132) is not used.

## Tolerance

rel 1e-9: closed form against a linear solve and a fixed point that converges in its first
iteration (losses do not depend on T_j); only rounding remains.

## Oracle

`oracle.py` computes the losses by numerical integration over one output period (the
`b6-spwm-igbt` oracle) and the temperatures by a full nodal solve of the 25-unknown network
(numpy), not by the series/parallel closed form above. All 13 values agree to < 1e-13.
