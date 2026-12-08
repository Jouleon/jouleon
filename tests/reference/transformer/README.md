# Transformer reference cases

Active cases for the multi-winding transformer element of wave 0 (V23-CORE-01, #232:
`jouleon_core::circuit::transformer`, schematic symbol `transformer`), run through the existing
tool `schematic_simulate`. Written for V23-VER-02 (#239) from the coupled-inductor T model in
the literature, independent of the Rust tests in `crates/jouleon-core/tests/circuit_transformer.rs`.
Oracle: [`tests/oracle/v23_transformer.py`](../../oracle/v23_transformer.py).

| Id | Checks |
|----|--------|
| `step-resistive-load` | DC step on winding 1, resistive load on winding 2: two time constants (leakage 0.39 µs, magnetizing 1.03 ms), current signs at the dots |
| `sine-steady-state` | sinusoidal steady state from phasors, initial winding currents `i0` |
| `centre-tap-sine` | three windings, centre-tapped secondary with two loads, 3-winding pin layout |
| `designer-example-flux` | transformer designer (#283, tool `transformer_design`): L_m = μ0·μ_r·N²·A_e/l_e, B̂ = V·D/(4·f·N·A_e), winding RMS currents I·√D and 2·I·√D (rel 1e-6); Dowell and leakage closed forms are verified in `crates/jouleon-core/tests/transformer_design.rs` |

## Model (restated from the literature)

Coupled-inductor T model with explicit leakage and the magnetizing inductance referred to
winding 1 (Erickson & Maksimović, *Fundamentals of Power Electronics*, 3rd ed., chapter "Basic
Magnetics Theory"): turns ratios n_k = N_k/N_1 (so a two-winding transformer with
n = N_p/N_s = 2 has n_2 = 0.5), magnetizing current i_m = Σ n_k·i_k, winding voltage
v_k = R_k·i_k + L_σk·di_k/dt + n_k·L_m·di_m/dt, i.e. v = R·i + L·di/dt with
L = L_m·n·nᵀ + diag(L_σ). The winding current i_k flows from the dotted pin a_k through the
winding to b_k; a current probe on the element `T1` (`T1.2`, `T1.3`) returns it.

In every case winding 1 is driven by the source V1 (a1 at its plus pin, b1 grounded) and each
other winding k is loaded by its own resistor R_k between a_k and b_k, so v_1 = v_src(t),
v_k = −R_k·i_k, and the circuit is the linear system L·di/dt = u(t) − (R_w + R_L)·i with
u = (v_src, 0, …). Transformer data of all cases: N = 10 : 5 (: 4), L_m = 100 µH,
L_σ = 2 / 0.5 (/ 0.32) µH, R_w = 0.1 / 0.025 (/ 0.016) Ω (the secondary values are the primary
ones scaled by n_k², so the referred leakage and resistance are equal per winding).

## Oracle routes

1. Step: eigen-decomposition of A = −L⁻¹·R, x(t) = x_ss + P·e^{Λt}·P⁻¹·(x₀ − x_ss); cross-check
   by the matrix exponential of the augmented system (1e-10).
2. Sine: phasors I = (R + jωL)⁻¹·U, i(t) = Im(I·e^{jωt}); the case sets the winding `i0` to
   Im(I) so the response is periodic from t = 0 (asserted).
3. Independent RK4 integration from the initial state at 0.1 ns (agreement 1e-9 of the scale).
4. Tolerance budget: the trapezoidal rule at the case's `dt_max` with linear interpolation at
   the sample times (how the solver reports samples) must deviate from the exact value by less
   than a tenth of the case tolerance (asserted for every expected value).

## Tolerances

Step case `rel_tol` 1e-3 (`abs_tol` 1e-6 for the zeros at t = 0), sine cases `abs_tol`
1e-3 × the peak of each signal. The trapezoidal budget is ≤ 3.2e-6 of the peak (step,
dt_max = 4 ns ≈ τ_σ/100) and ≤ 1.7e-6 (sine, dt_max = T/1000), so the tolerances leave a
factor ≥ 300 for the adaptive step control, while every physical effect the cases test is
≥ 1 % (winding resistance R_1/R_L' = 1 %, magnetizing current ≥ 12 % of the primary current,
leakage phase shift 7°).

Recorded run (2026-12-02, branch v23/ver02 at 6d0bffd, debug build): all 99 values pass;
largest deviations step 3.4e-6 A at `/samples/i_2/1` (0.8 % of the allowed), sine 1.6e-6 A
(0.2 %), centre tap 2.0e-6 A (0.09 %), in line with the trapezoidal budget.
