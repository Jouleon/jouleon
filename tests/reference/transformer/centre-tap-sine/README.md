# Transformer: three windings, centre-tapped secondary, sinusoidal steady state

Status **`active`**, tool `schematic_simulate`. Conventions: [`../README.md`](../README.md).
Oracle: [`tests/oracle/v23_transformer.py`](../../../oracle/v23_transformer.py).

## Circuit and tool call

Source as in `sine-steady-state` on winding 1. Transformer T1 with three windings (pins
a1/b1 on the left, a2 (2, −4), b2 (2, −2), a3 (2, 2), b3 (2, 4) on the right): a2 = `top`,
b2 = a3 = tap (both grounded), b3 = `bot`, i.e. the usual centre-tapped secondary with both
dots at the upper end of each half. R2 = 2.5 Ω from `top` to the tap, R3 = 1 Ω from the tap to
`bot`. Windings: N = 10 / 5 / 4, R = 0.1 / 0.025 / 0.016 Ω, L_σ = 2 / 0.5 / 0.32 µH,
L_m = 100 µH; `i0` at the steady state. Probes `i_1`, `i_2`, `i_3` (`T1`, `T1.2`, `T1.3`),
`v_2` = v(top) − v(0) = v_a2 − v_b2, `v_3` = v(0) − v(bot) = v_a3 − v_b3; `dt_max` = 20 ns,
samples every T/8 over the second period.

## Derivation

n = (1, 0.5, 0.4); each half is loaded by its own resistor, so v₂ = −R2·i₂, v₃ = −R3·i₃ and
the grounded tap carries no current. (R + jωL)·I = (10 V, 0, 0) with
L = L_m·n·nᵀ + diag(L_σ), R = diag(0.1, 2.525, 1.016) Ω:

- I₁ = 2.430503 A ∠ −20.153°, I₂ = 1.846673 A ∠ 168.134°, I₃ = 3.660755 A ∠ 166.042°;
- ampere-turn balance: I_m = I₁ + 0.5·I₂ + 0.4·I₃ = 0.297420 A ∠ −98.31° (small against the
  winding currents, as for an almost ideal transformer);
- half-winding voltages: |V₂| = 4.616682 V, |V₃| = 3.660755 V, ratio 1.261 (turns ratio 1.25;
  the loads differ), lagging the source by 11.9° and 14.0°: v₃ = v(tap) − v(bot) has the same
  sign as v₂ at every sample (dot convention of both halves).

Initial currents Im(I_k) = −0.837361, 0.379733, 0.882986 A.

## Tolerance

`abs_tol` 1e-3 × the peak of each signal; trapezoidal deviation ≤ 1.0e-6 of the peak
(oracle-asserted < tol/10). A swapped dot on one half flips the sign of v₃ and fails every
sample.
