# RC step response (transient)

Status **`pending`**: tool `transient_simulate` (proposal in [`../README.md`](../README.md)).

## Input

10 V DC source V1 from node `in` to ground, R1 = 1 kΩ from `in` to `out`, C1 = 1 µF from `out` to
ground, v_c(0) = 0, `initial_state: element_ic` (the source acts as a step at t = 0, no DC
operating point). τ = R·C = 1 ms, dt_max = 10 µs = τ/100, t_stop = 5 ms.
Samples at 0, 0.1, 0.5, 1, 2, 5 ms.

## Derivation

C·dv_c/dt = (V − v_c)/R, v_c(0) = 0 ⇒ v_c(t) = V·(1 − e^(−t/τ)); i_r(t) = (V − v_c)/R = V/R·e^(−t/τ).

| t | v_c in V | i_r in A |
|---|----------|----------|
| 0 | 0 | (not checked: 0⁻/0⁺ ambiguous) |
| 0.1 ms | 0.951626 | 9.04837e-3 |
| 0.5 ms | 3.934693 | 6.06531e-3 |
| 1 ms | 6.321206 | 3.67879e-3 |
| 2 ms | 8.646647 | 1.35335e-3 |
| 5 ms | 9.932621 | (not checked) |

`oracle.py`: `solve_ivp` (Radau, rtol 1e-12) with the closed form as self-check, and an own
fixed-step trapezoidal run at dt_max (max. relative error of v_c: 7.9e-6).

## Tolerances

rel 1e-4 at dt_max = τ/100, abs 1e-9 V at t = 0. Global error of a second-order method on
x' = −(x − V)/τ: e(t) ≈ c·(t/τ)·(h/τ)²·V·e^(−t/τ), c = 1/12 (trapezoidal), 2/9 (BDF2).
Relative to v_c: e/v_c ≤ c·(h/τ)² · max_x x·e^(−x)/(1 − e^(−x)) = c·(h/τ)² ≤ 2.2e-5.
Relative to i_r: c·(t/τ)·(h/τ)² ≤ 4.4e-5 for t ≤ 2τ (later i_r samples are left out for that
reason). So 1e-4 leaves a factor ≥ 2 for BDF2 and ≥ 6 for trapezoidal; a first-order method
(backward Euler, error ≈ (h/τ)/2 = 5e-3) fails on purpose. Assumes the start-up step is of
second order too (no backward-Euler start without step reduction).
