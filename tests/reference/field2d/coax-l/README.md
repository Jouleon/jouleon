# Coax inductance at DC (F2 planar)

Status **`pending`** (task P5-VER-01): `jouleon-fem2d` does not exist yet. Tool and field names are proposals, see [../README.md](../README.md#tool-and-field-names-are-proposals); renaming is allowed, changing inputs or values is not. Implementing task: P5-FEM-03.

## Proposed tool interface

`field2d_extract_rl`, `template: "coax"`, `geometry`: `r_inner` (a, solid inner conductor),
`r_outer_inner` (b), `r_outer_outer` (c, outer return conductor b..c); `materials.sigma`, `mu_r`;
`frequencies: [0.0]` (static). The inner conductor carries +I, the outer −I, both with uniform
current density (DC). A = 0 on r = c (the field outside the coax is zero). Result `results[0]`:
`l_h_per_m` (L' of the loop), `r_ohm_per_m` (R' of the loop).

## Input

a = 1 mm, b = 3.3 mm, c = 4 mm, copper, μ_r = 1.

## Derivation

Ampère: H(r) = I_enc(r)/(2πr) with I_enc = I·r²/a² (r < a), I (a < r < b),
I·(c² − r²)/(c² − b²) (b < r < c), 0 outside. L' = 2W'/I² with W' = ∫ μ0·H²/2 dA gives three terms:

- inner conductor: μ0/(8π) = 5.0000000e-8 H/m (the catalogue's μ0/(8π) term),
- gap: μ0/(2π)·ln(b/a) = 2.3878449e-7 H/m,
- thick outer conductor: μ0/(2π)·[c⁴·ln(c/b)/(c² − b²)² − (3c² − b²)/(4·(c² − b²))] = 1.4086799e-8 H/m
  (→ 0 for c → b, which recovers the catalogue formula of a thin return),

L' = 3.0287129e-7 H/m.
R' = 1/(σπa²) + 1/(σπ(c² − b²)) = 5.4880e-3 + 1.0741e-3 = 6.5620939e-3 Ω/m.

The outer conductor is given a thickness because a real FEM model needs a region for the return
current; its term is 4.7 % of L', so a model that ignores it fails the case.

## Tolerance

rel 0.5 % (static FEM, default mesh). L' is an energy quantity (O(h²)); R' at DC depends only on
the meshed conductor areas, whose polygon error is O(h²).

## Oracle

`oracle.py` integrates μ0·H(r)²·2πr piecewise by quadrature and asserts the three-term closed form
(agreement 2e-16).
