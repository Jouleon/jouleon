# Boost with switching energies that grow with the temperature

Status **`active`** (tool `boost_losses`, `e_on_tc` and `e_off_tc` of the inline MOSFET), interface in
[`../README.md`](../README.md).
Oracle: [`tests/oracle/v40_commutation_losses.py`](../../../oracle/v40_commutation_losses.py).

## Operating point

`boost-ccm-sync` (12 V to 48 V, 5 A, 200 kHz, ΔI = 4 A) at T_j = 125 °C. Switch energies 60 µJ (on) and 40 µJ (off)
at 50 A, 50 V and 25 °C, `e_on_tc` = 3.6·10⁻³ K⁻¹, `e_off_tc` = 0.8·10⁻³ K⁻¹. The first is the size of a 1200 V SiC
MOSFET whose freewheeling diode is a body diode: its recovery charge grows with the temperature.

## Model

E(T_j) = E_ref·(1 + TC·(T_j − 25 °C)), linear in current and voltage as before (Wintrich et al., *Application Manual
Power Semiconductors*, 2nd ed., SEMIKRON, 2015, section 3.3).

## Derivation

1. The low side turns on at the valley, 20 A − 2 A = **18 A**, and off at the peak, **22 A**, both against 48 V.
2. E_on = 60 µJ·(18/50)·(48/50)·(1 + 0.0036·100) = 20.736 µJ·1.36 = **28.20096 µJ**.
3. E_off = 40 µJ·(22/50)·(48/50)·(1 + 0.0008·100) = 16.896 µJ·1.08 = **18.24768 µJ**.
4. 200 kHz·46.44864 µJ = **9.289728 W**. At 25 °C it would be 7.5264 W.
5. The high side turns on and off with its channel in reverse: 0 W. Its body diode recovers in the E_on of the low side.

## Tolerance

`rel_tol` 1e-9 (closed form).
