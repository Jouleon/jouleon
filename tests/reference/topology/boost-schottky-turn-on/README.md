# Boost with a SiC Schottky diode, two turn-on energies

Status **`active`** (tool `boost_losses`, `freewheel` of the inline MOSFET and `recovery` of the inline diode), interface
in [`../README.md`](../README.md). Issue jouleon/jouleon#466.
Oracle: [`tests/oracle/v50_freewheel_turn_on.py`](../../../oracle/v50_freewheel_turn_on.py).

## Operating point

400 V to 800 V, 10 A, 50 kHz, ΔI = 8 A, T_j = 125 °C. Generic MOSFET (not a real part) with both energies at 40 A,
800 V and 25 °C: 400 µJ (+0.4 %/K) with a body diode, 200 µJ (+0.1 %/K) with a diode without recovery; E_off 100 µJ.

## Model

E_on of a double-pulse test contains the loss that the recovery current of the freewheeling device causes in the switch
(Wintrich et al., *Application Manual Power Semiconductors*, 2nd ed., SEMIKRON, 2015, section 3.3). The converter has a
Schottky diode, so the energy measured without recovery counts, with its own temperature coefficient.

## Derivation

1. D = 1 − 400/800 = 0.5, I_L = 10 A/(1 − 0.5) = 20 A. The switch turns on at the valley, **16 A**, and off at the peak, **24 A**,
   both against 800 V.
2. E_on = 200 µJ·(16/40)·(800/800)·(1 + 0.001·100) = **88 µJ**.
3. E_off = 100 µJ·(24/40) = **60 µJ**.
4. 50 kHz·148 µJ = **7.4 W**. The body-diode energy would give 50 kHz·(224 µJ + 60 µJ) = 14.2 W.
5. The Schottky diode has no recovery: 0 W.

## Tolerance

`rel_tol` 1e-9 (closed form).
