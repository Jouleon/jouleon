# Single thermal RC: temperature step response

Status **`active`**: tool `thermal_step_response` (P1-AI-03). The tool takes Z_th(t) of the Cauer
ladder from the core (`Cauer::to_foster`, exact modal solution, no time integration) and returns
T_j = T_a + P·Z_th(t). Input and result fields as proposed below.

## Proposed tool interface

Input: `power_w` (W, step at t = 0), `t_ambient` (°C, initial and reference temperature),
`cauer`, list of `{ "r_th": K/W, "c_th": J/K }` (a one-element ladder is the same as a one-element
Foster network), `times` (s). Result: `t_j_c`, list of junction temperatures in °C.

## Input

R = 0.8 K/W, C = 0.025 J/K (τ = R·C = 20 ms), P = 50 W, T_a = 25 °C. Times 0, 5 ms, 20 ms, 60 ms, 1 s.

## Derivation

Heat balance of the junction node: C·dT/dt = P − (T − T_a)/R, T(0) = T_a. Solution
T(t) = T_a + P·R·(1 − e^(−t/(R·C))), final value T_a + P·R = 65 °C.

| t | t/τ | T_j in °C |
|---|-----|-----------|
| 0 | 0 | 25 |
| 5 ms | 0.25 | 25 + 40·(1 − e^(−0.25)) = 33.847969 |
| 20 ms | 1 | 25 + 40·0.632121 = 50.284822 |
| 60 ms | 3 | 25 + 40·0.950213 = 63.008517 |
| 1 s | 50 | 65 (e^(−50) ≈ 2e-22) |

`oracle.py` computes the same from the matrix exponential of the state-space model.

## Tolerances

rel 1e-9: closed form. This assumes the tool evaluates the RC response exactly (analytically or
modally). If the tool integrates in time, replace the tolerance by one from a time-step study
(error ratio ≈ 2^p when halving dt, see physics-validation.md) and update this README.
