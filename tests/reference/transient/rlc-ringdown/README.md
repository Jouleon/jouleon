# Series RLC ring-down (transient)

Status **`pending`**: tool `transient_simulate` with the `ringdown` measure (proposal in
[`../README.md`](../README.md)).

## Input

C1 = 1 µF from `n1` to ground, precharged to v0 = 10 V; R1 = 2 Ω from `n1` to `n2`; L1 = 100 µH
from `n2` to ground, i0 = 0; `initial_state: element_ic`; t_stop = 0.3 ms (≈ 4.75 periods,
9 zero crossings, 10 extrema), dt_max = 0.1 µs. Measure `ring` on v_c with final value 0.

## Derivation

Loop: L·di/dt = v_c − R·i, C·dv_c/dt = −i ⇒ v_c'' + (R/L)·v_c' + v_c/(LC) = 0. Characteristic roots
λ = −α ± j·ω_d with α = R/(2L), ω_d = √(1/(LC) − α²) (underdamped since R < 2√(L/C) = 20 Ω).

- α = 2/(2·100e-6) = 1.0e4 1/s
- ω_0 = 1/√(LC) = 1.0e5 rad/s, ω_d = √(1e10 − 1e8) = 99 498.744 rad/s (f_d = 15.836 kHz)

v_c(t) = 10·e^(−αt)·(cos ω_d·t + (α/ω_d)·sin ω_d·t): zero crossings and extrema (at i = 0) are
spaced exactly π/ω_d and the extremum magnitudes fall as e^(−α·t_k), so the measure definition
returns α and ω_d exactly for the exact solution.

`oracle.py`: `solve_ivp` (DOP853, rtol 1e-12) with event location of the zero crossings and of
i_L = 0, then the measure as defined; agrees with the closed form to < 1e-9.

## Tolerances

rel 1e-3 (both). Error budget at dt_max = 0.1 µs (ω_0·h = 0.01):

- Trapezoidal rule: discrete eigenvalue λ_eq = ln((1 + λh/2)/(1 − λh/2))/h = λ + λ³h²/12 + …;
  evaluated by the oracle: α error 2.5e-5, ω_d error 8.0e-6. BDF2 (error constant 2/9 instead of
  1/12): about 2.7× larger, ≤ 7e-5.
- Crossings from linear interpolation between steps: time error ≈ h²/8·|d''/d'| ≈ 2.5e-11 s
  against a spacing of 31.6 µs (< 1e-6). Extrema from the largest sample: magnitude error
  ≤ (ω_0·h)²/8 = 1.25e-5 relative, which shifts α by < 1e-4 over the 0.3 ms window.

Total < 2e-4; 1e-3 leaves a factor 5 and still fails a first-order method (backward Euler adds
numerical damping ≈ ω_0²·h/2 = 500 1/s, i.e. 5 % in α).
