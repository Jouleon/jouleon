# DC-DC half bridge, periodic steady state of the switch currents

Status **`pending`**: tool `periodic_steady_state`, template `half_bridge` (proposal in
[`../README.md`](../README.md)).

## Input

Split ideal DC link V_dc = 400 V (two 200 V sources, midpoint M), ideal switches, no dead time,
D = 0.525, f_sw = 50 kHz (T = 20 µs), load from the switch node to M: R = 0.5 Ω in series with
L = 498.75 µH (τ = L/R = 997.5 µs ≫ T). dt_max = 20 ns, ss_tol = 1e-9.

## Derivation

Switch-node voltage against M: +V_dc/2 for D·T, −V_dc/2 for (1 − D)·T; mean (2D − 1)·V_dc/2 = 10 V.

- Mean load current, exact (v̄_L = 0): I = (2D − 1)·V_dc/(2R) = 20 A.
- Ripple, triangle approximation (constant R·i ≈ R·I during the period):
  ΔI = (V_dc/2 − R·I)·D·T/L = V_dc·D·(1 − D)/(L·f_sw) = 4 A.
- Mode-1 (triangle) switch currents, independent of the mode-1 code (CCM, valley 18 A > 0):
  I_hs,avg = D·I = 10.5 A, I_hs,rms = √(D·(I² + ΔI²/12)) = 14.515509 A,
  I_ls,avg = (1 − D)·I = 9.5 A, I_ls,rms = √((1 − D)·(I² + ΔI²/12)) = 13.807003 A
  (current convention of `../README.md`: both positive in buck operation).

## Tolerances

- `/signals/i_l/avg`: exact identity, rel 1e-6 (steady-state criterion).
- Switch avg/RMS and ΔI: rel **1e-3**. The true segments are exponential arcs with time constant
  τ; for a segment of length h the curvature i'' = −i'/τ moves the segment mean away from the
  endpoint mean by ≈ ΔI·h/(12τ). Relative to I: 4·10.5e-6/(12·997.5e-6·20) = 1.75e-4 (the exact
  PSS deviations are 1.6e-4 … 1.75e-4 for avg and RMS, 8e-6 for ΔI). The budget keeps a factor
  ≈ 5 for the tool's numerics (dt_max = T/1000, second-order: ≈ 1e-7).

`oracle.py`: exact PSS of the one-state piecewise-linear circuit (matrix exponential,
`quad`), compared with the closed forms using the case tolerances; asserts the curvature
estimate.
