# RL step response (transient)

Status **`pending`**: tool `transient_simulate` (proposal in [`../README.md`](../README.md)).

## Input

12 V DC source V1 from `in` to ground, R1 = 2 Ω from `in` to `mid`, L1 = 1 mH from `mid` to
ground, i_l(0) = 0, `initial_state: element_ic`. τ = L/R = 0.5 ms, dt_max = 5 µs = τ/100,
t_stop = 2.5 ms. Samples at 0, 0.05, 0.25, 0.5, 1, 2.5 ms.

## Derivation

L·di/dt = V − R·i, i(0) = 0 ⇒ i_l(t) = V/R·(1 − e^(−t/τ)), v_l(t) = V − R·i_l = V·e^(−t/τ).

| t | i_l in A | v_l in V |
|---|----------|----------|
| 0 | 0 | (not checked: 0 V before, 12 V after the step) |
| 0.05 ms | 0.570975 | 10.858049 |
| 0.25 ms | 2.360816 | 7.278368 |
| 0.5 ms | 3.792723 | 4.414553 |
| 1 ms | 5.187988 | 1.624023 |
| 2.5 ms | 5.959572 | (not checked) |

`oracle.py`: `solve_ivp` (Radau, rtol 1e-12), closed form as self-check, trapezoidal run at
dt_max (max. relative error i_l 7.9e-6, v_l up to 2τ 1.7e-5).

## Tolerances

rel 1e-4, abs 1e-9 A at t = 0. Same estimate as `transient/rc-step` (dual circuit, h/τ = 0.01):
≤ 2.2e-5 for i_l, ≤ 4.4e-5 for v_l up to 2τ with BDF2's error constant.
