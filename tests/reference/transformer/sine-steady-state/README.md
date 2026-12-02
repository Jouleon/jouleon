# Transformer: sinusoidal steady state into a resistive load

Status **`active`**, tool `schematic_simulate`. Conventions: [`../README.md`](../README.md).
Oracle: [`tests/oracle/v23_transformer.py`](../../../oracle/v23_transformer.py).

## Circuit and tool call

As `step-resistive-load`, with V1 = 10 V·sin(2π·50 kHz·t) (`{"Sine": {"offset": 0,
"amplitude": 10, "f": 50000, "phase": 0}}`) and the winding initial currents set to the steady
state (below). `t_stop` = 40 µs (two periods), `dt_max` = 20 ns (T/1000), samples every T/8 over
the second period (20 … 40 µs).

## Derivation

Phasors with v = Im(V̂·e^{jωt}), V̂ = 10 V: (R + jωL)·I = (V̂, 0), ω = 2π·50 kHz.
ωL = [[32.044, 15.708], [15.708, 8.011]] Ω, R = diag(0.1, 2.525) Ω:

- I₁ = 1.020747 A ∠ −24.275°, I₂ = 1.908891 A ∠ 173.219°;
- magnetizing I_m = I₁ + 0.5·I₂ = 0.307441 A ∠ −93.22° (almost exactly V/(ωL_m) = 0.318 A
  lagging by 90°, reduced by the drop in R₁ and L_σ1);
- load voltage v₂ = −2.5·i₂: amplitude 4.772228 V = 0.4772 of V̂ (ideal N₂/N₁ = 0.5; the
  difference is the leakage and resistance drop), lagging the source by 6.8°.

i_k(t) = Im(I_k·e^{jωt}); the `i0` of the windings are i_k(0) = Im(I_k) = −0.419647 A and
+0.225383 A, so the simulation starts in the steady state (no DC offset of the magnetizing
current, which would otherwise decay only with τ_m ≈ 1 ms). Samples: e.g. at t = T + T/4,
i₁ = 0.930495 A, i₂ = −1.895539 A, v₂ = 4.738848 V.

## Tolerance

`abs_tol` 1e-3 × the peak of each signal (0.95 mA for i₁, 1.9 mA for i₂, 4.7 mV for v₂).
Trapezoidal at T/1000: phase error ωt·(ωh)²/12 ≈ 4e-5 of the amplitude after two periods,
oracle-computed deviation ≤ 1.7e-6 of the peak. A wrong `i0` (e.g. ignored) leaves a DC offset
of 0.42 A in i₁ and fails.
