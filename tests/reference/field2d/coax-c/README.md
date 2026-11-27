# Coaxial capacitance (F4 planar)

Status **`pending`** (task P5-VER-01): `jouleon-fem2d` does not exist yet. Tool and field names are proposals, see [../README.md](../README.md#tool-and-field-names-are-proposals); renaming is allowed, changing inputs or values is not. Implementing task: P5-FEM-02.

## Proposed tool interface

`field2d_capacitance`, `template: "coax"`, `geometry`: `r_inner`, `r_outer` (m);
`materials.eps_r` (filling). Conductors: inner (index 0); the outer conductor is ground.
Result `c_matrix_f_per_m` = [[C']] in F/m.

## Input

a = 1 mm, b = 3.3 mm, ε_r = 2.1 (generic PTFE-like filling).

## Derivation

Gauss's law for a line charge q' on the inner conductor: E(r) = q'/(2π·ε·r) for a < r < b.
V = ∫_a^b E dr = q'·ln(b/a)/(2π·ε), so

C' = 2π·ε0·ε_r/ln(b/a) = 2π · 8.8541878128e-12 · 2.1/ln 3.3 = 9.7852464e-11 F/m.

## Tolerance

rel 0.5 % (physics-validation.md, "FEM at default mesh vs. exact solution, static"). Sources of
error: P1 discretisation, O(h²) for the energy-type quantity C', and the polygonal approximation
of both circles, also O(h²). With charge extraction by the residual or energy method both are
second order; 0.5 % leaves margin for a coarse default mesh (the oracle's own FEM is 2.3 % off with
only 4 × 16 elements, 0.15 % at 16 × 64).

## Oracle

`oracle.py` integrates 1/C' = ∫ dr/(2π·ε·r) numerically (series of thin cylindrical shells) and
asserts the closed form (agreement 1e-16).
