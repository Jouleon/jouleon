# Two devices on one heat sink with temperature-dependent losses

Status **`active`**: tool `shared_heatsink_temperatures` (P1-AI-03), core
`SharedHeatsink::solve_coupled` with default options (stop at a 1e-6 K residual).
Checks the multi-device electro-thermal fixed point of P1-CORE-06.

## Input

T_a = 40 °C, R_th,sa = 0.4 K/W.

| Device | P_fixed | P_c25 | α | R_th,jc | R_th,cs |
|--------|---------|-------|---|---------|---------|
| Q1 | 20 W | 8 W | 0.007 1/K | 0.5 K/W | 0.2 K/W |
| Q2 | 5 W | 6 W | 0.005 1/K | 0.8 K/W | 0.3 K/W |

P_i(T_j,i) = P_fixed,i + P_c25,i·(1 + α_i·(T_j,i − 25 °C)) (switching loss independent of T,
conduction loss with a linear R_DS(on) coefficient).

## Derivation

Temperature rises θ_i = T_j,i − T_a obey θ = M·P with the network matrix
M = R_sa·[1 1; 1 1] + diag(R_jc,i + R_cs,i) = [1.1 0.4; 0.4 1.5] K/W.
The losses are affine in θ: P = q + D·θ with
q_i = P_fixed,i + P_c25,i·(1 + α_i·(T_a − 25)) → q = (28.84, 11.45) W,
D = diag(P_c25,i·α_i) = diag(0.056, 0.03) W/K.
So (I − M·D)·θ = M·q, a linear 2×2 system:

- M·q = (1.1·28.84 + 0.4·11.45, 0.4·28.84 + 1.5·11.45) = (36.304, 28.711) K
- I − M·D = [0.9384 −0.012; −0.0224 0.955], det = 0.8959032
- θ_1 = (0.955·36.304 + 0.012·28.711)/det = 35.014852/0.8959032 = 39.083298 K → **T_j,1 = 79.083298 °C**
- θ_2 = (0.9384·28.711 + 0.0224·36.304)/det = 27.755612/0.8959032 = 30.980593 K → **T_j,2 = 70.980593 °C**
- P_1 = 28.84 + 0.056·39.083298 = 31.028665 W, P_2 = 11.45 + 0.03·30.980593 = 12.379418 W
- T_s = 40 + 0.4·(P_1 + P_2) = 57.363233 °C, T_c,1 = T_s + 0.2·P_1 = 63.568966 °C,
  T_c,2 = T_s + 0.3·P_2 = 61.077058 °C

The fixed-point iteration θ ← M·(q + D·θ) converges because the spectral radius of M·D is 0.0717 < 1.

`oracle.py` solves the same linear system with NumPy and cross-checks the temperatures with a
nodal solve of the 5-node network at the converged powers.

## Tolerances

rel 1e-6 for all values: the tool iterates the fixed point. Assuming a stop criterion of 1e-6 K
on the temperature step (as `buck_losses`), the error is ≤ ρ/(1 − ρ)·1e-6 K ≈ 8e-8 K, and
1e-6 relative (≈ 6e-5 K at 60–80 °C) is more than 10× the stop criterion. If the tool solves the
affine system directly, the values agree to rounding.
