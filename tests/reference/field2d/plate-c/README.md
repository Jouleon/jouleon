# Parallel-plate capacitance (F4 planar)

Status **`pending`** (task P5-VER-01): `jouleon-fem2d` does not exist yet. Tool and field names are proposals, see [../README.md](../README.md#tool-and-field-names-are-proposals); renaming is allowed, changing inputs or values is not. Implementing task: P5-FEM-02.

## Proposed tool interface

`field2d_capacitance`, `template: "parallel_plate"`, `geometry`: `width` (m), `layers` from the
bottom plate up, each `{thickness (m), eps_r}`; `side_boundary: "neumann"` (insulating sides,
∂φ/∂n = 0). Top plate is conductor 0, bottom plate is ground. Result `c_matrix_f_per_m` = [[C']].

## Input

Width 10 mm, one layer 1 mm thick, ε_r = 4.4 (generic FR-4-like value, not a datasheet value).

## Derivation

With Neumann sides there is no fringing: φ = V·y/d solves ∇·(ε∇φ) = 0 with φ = 0 at y = 0,
φ = V at y = d and ∂φ/∂x = 0 at the sides. Surface charge ε·V/d over width w gives

C' = ε0·ε_r·w/d = 8.8541878128e-12 · 4.4 · 0.01/0.001 = 3.8958426e-10 F/m.

(With periodic sides the same field results; the catalogue allows either. Neumann is proposed
because it needs no periodic constraint.)

## Tolerance

rel 1e-8: the exact potential is linear, P1 reproduces it on any mesh; only solver rounding
remains. A fringing-sized error (percent) means the side boundary is not Neumann.

## Oracle

`oracle.py` integrates 1/C' = ∫ dy/(ε·w) over the layer (shared with `plate-c-two-layer`).
