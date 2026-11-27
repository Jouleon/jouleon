# Parallel plate with two dielectric layers (F4 planar)

Status **`pending`** (task P5-VER-01): `jouleon-fem2d` does not exist yet. Tool and field names are proposals, see [../README.md](../README.md#tool-and-field-names-are-proposals); renaming is allowed, changing inputs or values is not. Implementing task: P5-FEM-02.

## Proposed tool interface

`field2d_capacitance`, `template: "parallel_plate"`, `geometry`: `width` (m), `layers` from the
bottom plate up, each `{thickness (m), eps_r}`; `side_boundary: "neumann"` (insulating sides,
∂φ/∂n = 0). Top plate is conductor 0, bottom plate is ground. Result `c_matrix_f_per_m` = [[C']].

## Input

Width 10 mm; bottom layer 0.4 mm, ε_r = 4.4; top layer 0.6 mm, ε_r = 1.0.

## Derivation

Normal D is continuous across the interface, so D = q'/w in both layers and E_i = D/ε_i. Then
V = D·(d1/ε1 + d2/ε2): two capacitors in series,

C' = w/(d1/(ε0·ε_r1) + d2/(ε0·ε_r2)) = 0.01/(0.4e-3/(ε0·4.4) + 0.6e-3/ε0) = 1.2815290e-10 F/m.

This checks the interface condition (piecewise ε in the assembly), which the single-layer case
cannot.

## Tolerance

rel 1e-8: the exact potential is piecewise linear in y with the kink on the interface. If the
interface is a mesh line (the template must put it there) P1 reproduces it exactly. A deviation of
order 1e-3…1e-2 means the interface cuts through elements or ε is assigned per node instead of per
element.

## Oracle

`oracle.py` integrates 1/C' = Σ ∫ dy/(ε(y)·w) layer by layer.
