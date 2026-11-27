# Thermal runaway through the shared heat sink → error

Status **`pending`**: tool `shared_heatsink_temperatures` (proposal, see `thermal/shared-heatsink/README.md`)
does not exist yet, and the runner cannot yet check for an expected error. The case carries
`"expect_error": true` with an empty `expected` list (same proposal as `topology/buck-runaway`):
it passes if and only if the tool returns an error.

## Input

T_a = 40 °C, R_th,sa = 2 K/W.

| Device | P_fixed | P_c25 | α | R_th,jc + R_th,cs |
|--------|---------|-------|---|-------------------|
| Q1 | 10 W | 40 W | 0.0075 1/K | 0.5 + 0.2 = 0.7 K/W |
| Q2 | 10 W | 50 W | 0.005 1/K | 0.8 + 0.3 = 1.1 K/W |

## Derivation

As in `thermal/shared-heatsink-coupled`: θ = M·(q + D·θ), M = [2.7 2; 2 3.1] K/W,
D = diag(0.3, 0.25) W/K. The iteration converges iff the spectral radius ρ(M·D) < 1.

- Each device alone on this sink would be stable: (R_sa + R_1)·D_1 = 2.7·0.3 = 0.81 < 1 and
  (R_sa + R_2)·D_2 = 3.1·0.25 = 0.775 < 1. A check per device is therefore not enough.
- Coupled: M·D = [0.81 0.5; 0.6 0.775], trace 1.585, det 0.62775 − 0.3 = 0.32775,
  λ_max = (1.585 + √(1.585² − 4·0.32775))/2 = (1.585 + 1.0959)/2 = **1.3405 ≥ 1** → runaway.

Why ρ ≥ 1 means no physical solution: M·D is a non-negative irreducible matrix and M·q > 0.
By the M-matrix theorem I − M·D has a non-negative inverse iff ρ(M·D) < 1; for ρ ≥ 1, a positive
left Perron vector y gives yᵀ(I − M·D)·θ = (1 − ρ)·yᵀθ ≤ 0 < yᵀM·q for any θ ≥ 0, so no
non-negative temperature rise satisfies the balance. The linear system itself may still be
solvable (here it is), but its solution has negative rises and is not physical — so a tool that
solves the affine system directly must check ρ (or the sign of the solution) and return an error.

`oracle.py` computes ρ with `numpy.linalg.eigvals` and raises for ρ ≥ 1.

## Tolerances

None (pass/fail on the error).
