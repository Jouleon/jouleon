# Transformer: DC step into a resistive load

Status **`active`**, tool `schematic_simulate`. Folder conventions and oracle routes:
[`../README.md`](../README.md). Oracle: [`tests/oracle/v23_transformer.py`](../../../oracle/v23_transformer.py).

## Circuit and tool call

Schematic (in `case.json`): V1 = 10 V DC (`{"Dc": {"value": 10}}`) from net `p` to ground;
transformer T1 (2 windings) with a1 = `p`, b1 = ground, a2 = `out_p`, b2 = `out_n` (secondary
isolated, referenced by the element); R2 = 2.5 Ω from `out_p` to `out_n`. Winding data:
N₁ = 10, R₁ = 0.1 Ω, L_σ1 = 2 µH; N₂ = 5, R₂ = 25 mΩ, L_σ2 = 0.5 µH; L_m = 100 µH (winding 1);
all `i0` = 0. Options: `initial_state` `element_ic`, `t_stop` = 20 µs, `dt_max` = 4 ns, extra
probes `i_1` (current of `T1`), `i_2` (`T1.2`), `v_2` = v(out_p) − v(out_n), samples at
0, 0.1, 0.2, 0.5, 1, 2, 5, 10, 20 µs.

## Derivation

n = (1, 0.5), L = L_m·n·nᵀ + diag(L_σ) = [[102, 50], [50, 25.5]] µH,
R = diag(0.1, 2.5 + 0.025) Ω, u = (10 V, 0). L·di/dt = u − R·i, i(0) = 0, so
i(t) = i_ss + P·e^{Λt}·P⁻¹·(0 − i_ss) with i_ss = R⁻¹·u = (100 A, 0) and the eigenvalues of
−L⁻¹R: −2.574276e6 s⁻¹ (τ_σ = 0.388 µs: both leakages against R₁ + R₂' + R_L' = 10.2 Ω
referred) and −971.15 s⁻¹ (τ_m = 1.030 ms: L_m against R₁ ∥ (R₂' + R_L')).

| t | i_1 (A) | i_2 (A) | v_2 = −R2·i_2 (V) |
|---|---------|---------|-------------------|
| 0.1 µs | 0.223734 | −0.436441 | 1.091102 |
| 0.5 µs | 0.731048 | −1.391774 | 3.479435 |
| 2 µs | 1.130124 | −1.908883 | 4.772206 |
| 20 µs | 2.848799 | −1.886783 | 4.716959 |

(all nine samples in `case.json`). Plausibility by hand after the leakage transient: the
secondary current referred to the primary is n₂·i₂ ≈ −V/(R₁ + R₂' + R_L') = −0.98 A, so
i₂ ≈ −1.9 A (negative: it leaves the dot into the load) and v₂ ≈ 0.5·10 V·10/10.2 = 4.9 V less
the drop of the growing magnetizing current in R₁; the magnetizing current
i_m = i₁ + 0.5·i₂ ramps at ≈ 9.7 V/100 µH ≈ 0.097 A/µs (1.905 A at 20 µs).

## Tolerance

`rel_tol` 1e-3 and `abs_tol` 1e-6 (the zeros at t = 0). Trapezoidal at 4 ns (≈ τ_σ/97) with
linear interpolation deviates by at most 6.0e-6 A (3.2e-6 of the peak, oracle-asserted
< tol/10). An error in the referral of R₂ or L_σ2 (factor n₂² = 0.25) or in the coupling sign
changes the early samples by > 1 %.
