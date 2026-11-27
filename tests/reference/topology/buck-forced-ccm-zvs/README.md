# Buck in forced CCM with negative valley current (ZVS turn-on)

Status `active` (tool `buck_losses`).

**What it checks.** (1) The RMS formula with a ripple larger than the DC current,
I_L,rms² = I² + ΔI²/12, which stays valid in a synchronous buck because the current is still a
full triangle (it just crosses zero). (2) The symmetric hard/soft switching rule at a negative
valley current: the high-side turn-on is zero-voltage switched and contributes no turn-on energy
(only the high-side turn-off at the peak counts), and the low side turns off hard at |I_valley|.

## Input

V_in = 48 V, V_out = 12 V, I = 2 A, ΔI = 8 A (valley −2 A, peak 6 A), f_sw = 200 kHz,
T_a = 40 °C, two `example-si-100v`, R_th,ca = 2 K/W (R_th,ja = 2.5 K/W).

Part data: R_DS(on),25 = 4 mΩ, α = 0.007 1/K, E_on = 60 µJ, E_off = 40 µJ at 50 A / 50 V.

## Derivation

Why the turn-on is soft: at the end of the off-time the inductor current is −2 A, i.e. it flows
from the output into the switch node. When the low side turns off, this current charges the
switch node up to V_in and then flows through the high-side body diode. The high side turns on
with (nearly) zero drain-source voltage, so there is no current-voltage overlap: E_on ≈ 0. Within
the linear-scaling model this is E_on·max(I_valley, 0)/I_ref. Coss energy and dead-time conduction
are outside the model.

Why the low side turns off hard: it carries the −2 A at the end of its on-time and, when it
turns off, it has to drive the node swing from 0 to V_in itself (no body diode takes over the
current) — the mirror image of a high-side turn-off at a positive peak. The buck model uses the
symmetric event rule of the DC-DC half bridge (`topology/half-bridge-dcdc-d05/README.md`,
`jouleon_core::topology::HardSwitchedCurrents`):
E_off,LS(2 A) = 200 kHz·40 µJ·(2/50)·(48/50) = 0.3072 W.

1. D = 0.25.
2. I_L,rms² = 4 + 64/12 = 9.333333 A². I_rms,HS² = 2.333333 A², I_rms,LS² = 7.0 A².
3. P_sw,HS = 200 kHz · (60 µJ·0 + 40 µJ·6/50) · 48/50 = 200e3 · 4.8e-6 · 0.96 = 0.9216 W.
   P_sw,LS = 200 kHz · 40 µJ·2/50 · 48/50 = 200e3 · 1.6e-6 · 0.96 = 0.3072 W (hard turn-off at
   |I_valley| = 2 A); the low-side turn-on at the 6 A peak is ZVS.
4. HS: P_c0 = 2.333333·0.004 = 9.3333 mW, k = 2.5·0.0093333·0.007 = 1.633e-4,
   T_j = (40 + 2.5·(0.9216 + 0.0093333·0.825))/(1 − k) = 42.330164 °C, P_c = 10.4656 mW.
   LS: P_c0 = 28 mW, k = 4.9e-4, T_j = (40 + 2.5·(0.3072 + 0.028·0.825))/(1 − 4.9e-4)
   = 40.82575/0.99951 = 40.845764 °C, P_c = 0.028·(1 + 0.007·15.845764) = 31.1058 mW.
5. Total = 0.0104656 + 0.9216 + 0.0311058 + 0.3072 = 1.270371 W.

The numbers in `case.json` come from `oracle.py` (waveform integrated numerically, valley/peak read
from the waveform, symmetric switching rule applied, root finder for T_j).

## Change history

- Issue #42 (P1-CORE-09), **model change per #42**: the buck model adopted the symmetric
  hard/soft switching rule (decided by Lukas). Changed expected values (old → new):
  `/low_side/switching_w` 0 → 0.3072 W (now rel 1e-9 instead of abs 1e-12),
  `/low_side/conduction_w` 0.030955168 → 0.031105770 W, `/low_side/t_j_c` 40.077388 →
  40.845764 °C, `/total_w` 0.963020739 → 1.270371341 W. High-side values are unchanged.
  The shared oracle `../buck_oracle.py` applies the same event table as
  `../half_bridge_oracle.py`; the other `buck-*` cases have a valley current ≥ 0 and keep their
  values.

## Tolerances

As in `topology/buck-zero-ripple`: duty rel 1e-12, switching rel 1e-9 (both switches),
coupled values rel 1e-6
(fixed-point stop 1e-6 K, k < 5e-4).
