# Phase-shifted full bridge with recovery of the rectifier diodes

Status **`active`** (tool `full_bridge_losses`), a variant of
[`../full-bridge-psfb-duty-loss`](../full-bridge-psfb-duty-loss/).
Oracle: [`tests/oracle/v40_commutation_losses.py`](../../../oracle/v40_commutation_losses.py).

## Operating point

`full-bridge-psfb-duty-loss` (400 V to 48 V, 20 A, n = 4, L_lk = 5 µH, 100 kHz) with E_rec = 20 µJ at 20 A and 200 V.

## Model

While the bridge freewheels, one diagonal pair of the rectifier diodes still carries the whole output current. When the
bridge applies the next voltage, +V_in, the primary current reverses, all four diodes conduct for this commutation, and the
pair gives its current to the other one; at −V_in it is the other way round. Each diode turns off once
per period. It commutates the current of the output inductor at the start of the commutation, I_0, against V_in/n.
The datasheet E_rec is used unchanged. It belongs to the di/dt of the datasheet; here it is n·V_in/L_lk or less.

## Derivation

1. I_0 = n·4.5437997 A = **18.175199 A** (`/primary/b_lower/i_off_a` of the older case times n), V_in/n = **100 V**.
2. E_rec = 20 µJ·(18.175199/20)·(100/200) = **9.087599 µJ**; at 100 kHz **0.908760 W** per diode, 3.635 W in total.

## Tolerance

`rel_tol` 1e-9 (closed form).
