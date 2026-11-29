# Buck with losses: energy balance per period

Status **`pending`**: tool `periodic_steady_state`, template `buck` (proposal in
[`../README.md`](../README.md)).

## Input

As `transient/buck-ideal-ss` (48 V, D = 0.25, 100 kHz, L = 22 µH, C = 470 µF, 1.2 Ω load) plus
resistive losses: R_on,HS = 10 mΩ, R_on,LS = 8 mΩ (`{"r_on": …}`, no switching energies),
R_L = 5 mΩ, ESR = 20 mΩ.

## Derivation

In the PSS the stored energies ½L·i_L² and ½C·v_C² return to their start value after one period,
so ∫_T p_in dt = ∫_T p_out dt + Σ ∫_T R_k·i_k² dt exactly:

P_in = (1/T)∫_on V_in·i_L, P_out = (1/T)∫ v_out²/R, P_HS = R_on,HS·(1/T)∫_on i_L²,
P_LS = R_on,LS·(1/T)∫_off i_L², P_L = R_L·(1/T)∫ i_L², P_ESR = ESR·(1/T)∫ i_C².

The individual terms have no simple closed form with ESR and R_on; their values come from the
exact PSS of the piecewise-linear circuit (`oracle.py`: matrix exponentials, (I − Φ)·x0 = φ,
`quad` of each product, no time stepping). Results: P_in = 118.711274 W, P_out = 117.345312 W,
P_HS = 0.248144 W, P_LS = 0.594936 W, P_L = 0.495907 W, P_ESR = 0.026975 W, Σ = 1.365962 W.
The oracle's own residual is 5e-13 W.

## Tolerances

- `/power/energy_residual_w`: abs **1e-6·P_in = 1.187e-4 W** (issue #119). A consistent
  integrator (powers integrated with the same quadrature as the states, switching instants hit
  exactly) closes the balance to the steady-state criterion: the stored-energy change over a
  period at ss_tol = 1e-9 is ≈ 1e-9·(½L·I² + ½C·V²)·f_sw ≈ 3e-6 W ≪ 1.2e-4 W.
- Powers and losses: rel **1e-5** (ESR loss rel **1e-4**). Time-step error at dt_max = T/1000 with
  a second-order method on near-linear segments ≈ 1e-7; trapezoidal quadrature of i² on the
  triangle ≈ (dt/T)² ≈ 1e-6; ESR loss is integrated from a current with a step at the
  switching instants, so its quadrature error is larger and gets a factor 10.
- `/losses/high_side/switching_w`: 0 (resistive switch without energies), abs 1e-12 W.
