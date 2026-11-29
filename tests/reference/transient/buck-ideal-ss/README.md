# Ideal buck, periodic steady state

Status **`pending`**: tool `periodic_steady_state`, template `buck` (proposal in
[`../README.md`](../README.md)).

## Input

V_in = 48 V, D = 0.25, f_sw = 100 kHz (T = 10 µs), ideal switches (`r_on` 0), no dead time,
L = 22 µH (R_L = 0), C = 470 µF (ESR = 0), load R = 1.2 Ω. dt_max = 10 ns, ss_tol = 1e-9.

## Derivation

Ideal, lossless, CCM (valley current 7.95 A > 0). Period averages in steady state: v̄_L = 0 and
ī_C = 0.

| Quantity | Closed form | Value | Kind |
|----------|-------------|-------|------|
| `/signals/v_out/avg` | V_out = D·V_in (volt-second balance; v̄_sw = D·V_in, v̄_L = 0) | 12 V | exact |
| `/signals/i_l/avg` | I_L = V_out/R (ī_C = 0) | 10 A | exact |
| `/signals/i_hs/avg` | D·I_L (triangle) | 2.5 A | approximation |
| `/signals/i_l/pp` | ΔI_L = (V_in − V_out)·D/(L·f_sw) | 4.090909 A | approximation |
| `/signals/v_out/pp` | ΔV = ΔI_L/(8·f_sw·C) (triangular i_C into C) | 10.880 mV | approximation |

## Tolerances (written error estimate)

The approximations assume a constant output voltage during the switching period. With the
output ripple ΔV:

- ΔI_L: the inductor sees V_in − v_out(t) during the on-time; the mean of v_out over the on-time
  differs from V_out by at most ΔV/2, so |δ(ΔI_L)|/ΔI_L ≤ ΔV/(2·(V_in − V_out)) = 1.5e-4.
  Tolerance rel **5e-4** (estimate × 3, the exact value uses all of the estimate: +1.51e-4).
- ΔV: (a) the load takes the ripple current ΔV/R, so i_C is not exactly the inductor ripple:
  ≤ 1/(8·f_sw·R·C) = 2.2e-3; (b) curvature of i_L from (a) above: ≤ ΔV/(V_in − V_out) = 3e-4.
  Sum 2.5e-3, tolerance rel **3e-3** (exact deviation +2.4e-4: (a) is a phase-shifted
  contribution and much smaller than its bound).
- V_out, I_L: exact identities; rel **1e-6** budgets the steady-state criterion ss_tol = 1e-9
  and the averaging quadrature.
- I_hs,avg = D·I_L holds exactly only for a straight on-segment; the curvature from the output
  ripple shifts it by 1.0e-7 (exact solution), inside rel 1e-6.

Time step: switching instants are hit exactly; the slowest state dynamics (LC, f_0 = 1.56 kHz)
give a trapezoidal error ≈ (ω_0·dt)²/12 ≈ 1e-11, negligible.

`oracle.py`: exact PSS of the piecewise-linear circuit (matrix exponentials, (I − Φ)·x0 = φ,
`quad` integrals, solve_ivp periodicity check), compared with the closed forms using the case
tolerances (it uses 30 % of the ΔI budget, 8 % of the ΔV budget); the two error estimates are
asserted.
