# Foster network step response Z_th(t)

Status **`pending`**: no tool returns Z_th(t) yet. Proposed tool `thermal_impedance` (name and
fields are a proposal; the tool author may rename them and update `case.json` accordingly, but
not the values). The core function exists (`Foster::z_th`), so the case can go `active` as soon
as a tool exposes it.

## Proposed tool interface

Input: `foster`, list of `{ "r_th": K/W, "tau": s }`; `times`, list of t in s.
Result: `r_th` (K/W, steady state) and `z_th`, list of Z_th(t) in K/W in the order of `times`.

## Input

Generic 3-element network (illustrative, no real part): (R_i, τ_i) = (0.05 K/W, 0.1 ms),
(0.15 K/W, 2 ms), (0.30 K/W, 50 ms). Times 0, 1 ns, 0.1 ms, 1 ms, 10 ms, 100 ms, 10 s.

## Derivation

Each Foster element is a parallel R_i‖C_i with C_i = τ_i/R_i; the elements are in series and the
same power P flows into each. For a unit step, element i reaches ΔT_i(t) = R_i·(1 − e^(−t/τ_i)),
so Z_th(t) = Σ R_i·(1 − e^(−t/τ_i)).

| t | Z_th(t) in K/W | Note |
|---|----------------|------|
| 0 | 0 | exact limit |
| 1 ns | 5.80997e-7 | early-time limit Z ≈ t·Σ R_i/τ_i = 1e-9·581 = 5.81e-7 |
| 0.1 ms | 0.0395210 | 0.05·0.63212 + 0.15·0.04877 + 0.30·0.0019980 |
| 1 ms | 0.1149585 | |
| 10 ms | 0.2533701 | |
| 100 ms | 0.4593994 | |
| 10 s | 0.5 | steady state Σ R_i (e^(−200) is negligible) |

R_th = Σ R_i = 0.5 K/W.

The values in `case.json` were evaluated as −R_i·expm1(−t/τ_i) to avoid cancellation at small t.
A plain `1 − exp(−t/τ)` loses digits at t = 1 ns (relative error about 3e-11), which still passes the
tolerance. `oracle.py` uses another route: the matrix exponential of the Foster state-space model
(Van Loan block form, `scipy.linalg.expm`), no exponential sum.

## Tolerances

Z_th(0): abs 1e-15 K/W (exact zero). R_th: rel 1e-12 (a sum). Z_th(t > 0): rel 1e-9, closed-form
arithmetic with slack for the 1 − exp cancellation at 1 ns.
