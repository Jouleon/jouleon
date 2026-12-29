# Push-pull whose current commutates through the leakage

Status **`active`** (tool `push_pull_losses` with `l_lk`), interface in [`../README.md`](../README.md).
Oracle: [`tests/oracle/v32_push_pull_leakage.py`](../../../oracle/v32_push_pull_leakage.py).

## Operating point

`push-pull-diode` with a transformer leakage of 100 nH, referred to one primary half. Switch energies 60 µJ
(on) and 40 µJ (off) at 50 A and 50 V.

## Model

In a double-pulse test the switch carries the full voltage while its current rises. In the push-pull the
inductance L of the commutation loop takes a part of it, L·(di/dt). With the current rise of the hard edge, the
energy falls to

E_on(L)/E_on = V_in/(V_in + L·di/dt), di/dt = (I_ref/t_ri)·√(i/I_ref), t_ri = E_on,ref/(V_ref·I_ref)

(square-law channel, gate voltage with a constant rate: B. J. Baliga, *Fundamentals of Power Semiconductor
Devices*, 2nd ed., ch. 6). This is an estimate. Its check against simulated switching edges is
`tests/push_pull_leakage.rs` in jouleon-core: within 0.12 of the hard energy at the gate resistance that gives
the datasheet energy, up to 0.3 too high with a faster gate or at 48 V.

L is not the whole leakage. It is split into l_lk/2 on each primary half and l_lk/(2n²) on each secondary half.
While both rectifiers conduct, i_a − i_b = n·i_p. The two secondary halves give
2·v = l_lk/(2n²)·d(i_a − i_b)/dt, so n·v = l_lk/4·di_p/dt, and the primary loop gives
V_in = (l_lk/2 + l_lk/4)·di_p/dt: **L = 0.75·l_lk**.

Clamp: at each turn-off L resets with I_off against V_cl − V_in into the clamp, V_cl = 3·V_in (circuit template):
P = 2·f·½·L·I_off²·V_cl/(V_cl − V_in).

## Derivation

1. The switch turns on at i = 9 A/1.5 = **6 A** against **24 V** (both switches were off, so the half windings
   have 0 V) and turns off at 11 A/1.5 = **7.333333 A** against **48 V**.
2. t_ri = 60 µJ/(50 V·50 A) = 24 ns, di/dt = 50 A/24 ns·√(6/50) = **0.721688 A/ns**.
3. Factor 24/(24 + 75 nH·0.721688 A/ns) = 24/78.126588 = **0.307194**.
4. E_on = 60 µJ·(6/50)·(24/50)·0.307194 = **1.061662 µJ**, E_off = 40 µJ·(7.333333/50)·(48/50) = **5.632 µJ**.
5. Per switch at 100 kHz: **0.669366 W**. Without leakage it would be 0.9088 W.
6. Clamp: 100 kHz·75 nH·(7.333333 A)²·72/48 = **0.605 W**.

The leakage does not change the currents or the duty cycle of mode 1.

## Tolerance

`rel_tol` 1e-9 (closed form).
