# Buck with GaN HEMTs, two turn-on energies

Status **`active`** (tool `buck_thermal`, `freewheel` of the inline device), interface in [`../README.md`](../README.md).
Issue jouleon/jouleon#466.
Oracle: [`tests/oracle/v50_freewheel_turn_on.py`](../../../oracle/v50_freewheel_turn_on.py).

## Operating point

400 V to 200 V, 10 A, ΔI = 4 A, 200 kHz. Generic HEMT (not a real part): E_on at 20 A and 400 V is 90 µJ against a pn diode
and 30 µJ against the same HEMT, E_off 10 µJ. It has no body diode (`recovery_free`).

## Model

The freewheeling device of a buck is the switch at the other position. A HEMT that conducts in reverse stores no charge, so
the energy measured without recovery counts (Wintrich et al., *Application Manual Power Semiconductors*, 2nd ed., SEMIKRON,
2015, section 3.3, for the share of the recovery in E_on).

## Derivation

1. The high side turns on at 10 A − 2 A = 8 A and off at 12 A, both against 400 V.
2. E_on = 30 µJ·8/20 = 12 µJ, E_off = 10 µJ·12/20 = 6 µJ, 200 kHz·18 µJ = **3.6 W**. With 90 µJ it would be 8.4 W.
3. Conduction of the high side: 0.05 Ω·0.5·(10² + 4²/12) A² = **2.53333 W**.
4. The low side turns on and off with its channel in reverse: 0 W.

## Tolerance

`rel_tol` 1e-9 (closed form; no value depends on the temperature).
