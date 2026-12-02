# Flyback in DCM with leakage inductance and RCD clamp

Status **`active`** (V23-AI-02): tool `flyback_losses` (V23-AI-01); the core model is exact in DCM
since V23-AI-02 (the rectifier triangle rises from zero during the leakage reset, see the module docs
of `jouleon_core::topology::flyback`). Oracle:
[`tests/oracle/v23_flyback.py`](../../../oracle/v23_flyback.py).

## Expected tool call

As `flyback-dcm` (6 W) with `l_lk` = 1 µH (primary) and `v_clamp` = 60 V. Convention (stub:
"clamp voltage > n·v_out"): V_cl is the voltage of the clamp capacitor between the input rail
and the drain, so the drain peaks at V_in + V_cl = 108 V.

## Model and source

During the on-time L_m and L_lk carry the same current: I_pk = V_in·t_on/(L_m + L_lk). At
turn-off the leakage current is reset by the clamp, v_Llk = −(V_cl − n·V_out), during
t_r1 = L_lk·I_pk/(V_cl − n·V_out); meanwhile the secondary conducts and i_m falls at
n·V_out/L_m, and the secondary current n·(i_m − i_lk) rises from 0. The clamp absorbs
V_cl·½·I_pk·t_r1 = ½·L_lk·I_pk²·V_cl/(V_cl − n·V_out) per period: the leakage energy plus the
part of the magnetizing energy that flows into the clamp while L_lk resets (standard RCD-clamp
result, e.g. the flyback chapters of Erickson & Maksimović and of Basso, *Switch-Mode Power
Supplies*). Energy balance per period:
½·(L_m + L_lk)·I_pk² = P_out·T + ½·L_lk·I_pk²·V_cl/(V_cl − n·V_out), i.e.
P_out·T = ½·I_pk²·[L_m − L_lk·n·V_out/(V_cl − n·V_out)].

## Derivation

1. κ = 100 µH − 1 µH·24/36 = 99.3333 µH; I_pk = √(2·6·10 µs/κ) = **1.099115 A**.
2. t_on = (L_m + L_lk)·I_pk/V_in = 2.312721 µs, **D = 0.231272**.
3. P_cl = 100 kHz·½·1 µH·1.208054 A²·60/36 = **0.100671 W**; input power
   ½·101 µH·1.208054·100 kHz = 6.100671 W = 6 W + P_cl (check).
4. Switch: I_avg = ½·I_pk·D = **0.127097 A** (= 6.100671/48), I_rms = I_pk·√(D/3) =
   **0.305172 A**, on at **0**, off at **1.099115 A**, blocking V_in + V_cl = **108 V**,
   conduction **1.862594 mW**.
5. Rectifier: t_r1 = 30.53 ns, i_m(t_r1) = I_pk − 24·t_r1/L_m = 1.091788 A, secondary peak
   2.183576 A, total conduction t_r1 + L_m·i_m(t_r1)/(n·V_out) = 4.579648 µs:
   I_avg = **0.5 A** = I_out (check), I_rms = **0.853146 A**, current at the start **0** (it
   rises from 0 while the leakage resets) and at the end **0**, blocking **36 V**, conduction
   **0.214557 W**.

First-order comparison (not expected values): neglecting L_lk in I_pk and D (the
`flyback-dcm` numbers) is off by 0.3 % in I_pk and 1.3 % in D; the clamp loss ½·L_lk·I_pk²·f
without the V_cl/(V_cl − nV_out) factor is 40 % low.

## Oracle route

Magnetizing and leakage currents on a fine grid (ramp, clamp reset, secondary conduction while
i_m > i_lk), D by bisection on the simulated average output current, the clamp current on its
own fine grid over the 30 ns reset; agreement 2e-5. Power balance and ⟨i_sec⟩ = I_out to 1e-12.

## Tolerance

`rel_tol` 1e-9, `abs_tol` 1e-9 A for the zero currents (closed form).
