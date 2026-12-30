# Boost with a SiC Schottky diode, only the body-diode energy known

Status **`active`** (tool `boost_losses`), interface in [`../README.md`](../README.md). Issue jouleon/jouleon#466.
Oracle: [`tests/oracle/v50_freewheel_turn_on.py`](../../../oracle/v50_freewheel_turn_on.py).

Operating point of [`boost-schottky-turn-on`](../boost-schottky-turn-on/README.md), but the datasheet states only the
400 µJ (+0.4 %/K) measured with a body diode. Nothing is guessed: that energy counts, and a warning says that the loss is
too high (`expect_warnings`).

## Derivation

1. E_on = 400 µJ·(16/40)·(1 + 0.004·100) = **224 µJ**, E_off = 100 µJ·(24/40) = **60 µJ**.
2. 50 kHz·284 µJ = **14.2 W**, 6.8 W more than with the energy that fits the diode.

## Tolerance

`rel_tol` 1e-9 (closed form).
