# Resistor as heat source of a drawn thermal network

Status **`active`**: tool `circuit_losses` (V3.17.7, #474). 10 V DC at a resistor with R_ref = 10 Ω at T_ref = 25 °C and the temperature
coefficient α = 0.004 1/K. Its losses heat the drawn thermal resistance R_th = 5 K/W to an ambient of 25 °C. There is no semiconductor.

## Derivation

With θ = T − T_a and T_ref = T_a the loss is P = U²/(R_ref·(1 + α·θ)) and the temperature rise θ = R_th·P. Together

    α·θ² + θ − R_th·U²/R_ref = 0,   θ = (−1 + √(1 + 4·α·R_th·U²/R_ref))/(2·α) = 42.705 K.

So T = 67.705 °C, P = θ/R_th = 8.541 W and R = 10 Ω·(1 + α·θ) = 11.708 Ω. Without α the resistor would have 10 W and 75 °C.

## Tolerances

rel 1e-5: temperature and circuit are repeated until the temperature changes by less than the tolerance of the iteration.
