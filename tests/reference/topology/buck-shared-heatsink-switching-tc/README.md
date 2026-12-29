# Buck on one heat sink, switching energies over the temperature

Status **`active`** (tool `buck_thermal`), a variant of [`../buck-shared-heatsink`](../buck-shared-heatsink/).
Oracle: [`tests/oracle/v40_commutation_losses.py`](../../../oracle/v40_commutation_losses.py).

## Operating point

`buck-shared-heatsink` (48 V to 12 V, 20 A, 200 kHz, ΔI = 4 A, T_a = 40 °C) with `e_on_tc` = 3.6·10⁻³ K⁻¹ and
`e_off_tc` = 0.8·10⁻³ K⁻¹ for both switches; R_DS(on) stays constant, so the feedback is linear.

## Derivation

1. At 25 °C: 200 kHz·E_on = 200 kHz·60 µJ·(18/50)·(48/50) = **4.1472 W**, 200 kHz·E_off = 200 kHz·40 µJ·(22/50)·(48/50)
   = **3.3792 W**. Conduction 0.401333 W and 1.204 W.
2. Slope g = 4.1472·0.0036 + 3.3792·0.0008 = **0.01763328 W/K**.
3. High side: T_h = 40 + 1.1·(0.401333 + 7.5264 + g·(T_h − 25)) + 0.5·1.204, with 1.1 K/W = 0.4 + 0.2 + 0.5. So
   T_h = (40 + 1.1·(7.927733 − 0.440832) + 0.602)/(1 − 1.1·g) = 48.837591/0.980603 = **49.803613 °C**.
4. Switching loss 7.5264 + g·24.803613 = **7.963769 W**. Total 7.963769 + 0.401333 + 1.204 = **9.569102 W**.
5. T_s = 40 + 0.5·9.569102 = **44.784551 °C**, T_l = T_s + 0.7·1.204 = **45.627351 °C**.

## Tolerance

`rel_tol` 1e-6 (the tool iterates the temperatures).
