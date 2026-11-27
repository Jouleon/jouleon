# Laplace equation, manufactured solution, P1 convergence order

Status **`pending`** (task P5-VER-01): `jouleon-fem2d` does not exist yet. Tool and field names are proposals, see [../README.md](../README.md#tool-and-field-names-are-proposals); renaming is allowed, changing inputs or values is not. Implementing task: P5-FEM-01.

## Proposed tool interface

`field2d_convergence` with `problem: "laplace_manufactured"`, `element: "p1"` and `h`, the list of
mesh sizes (m, here the unit square, so dimensionless in effect). The tool solves on a mesh of each
size and returns the orders of the last two levels: `l2_order` = log2(‖e‖_L2(h)/‖e‖_L2(h/2)) and
`h1_order` likewise for the H1 seminorm |e|_1 = ‖∇(u − u_h)‖_L2, with e = u − u_h.
Optional extra fields (`l2_error`, `h1_error` per level) are welcome but not checked.

## Problem

Δu = 0 on Ω = (0, 1)², u = g on ∂Ω with g taken from the exact solution

u(x, y) = sin(πx)·sinh(πy)/sinh(π).

u is harmonic: ∂²u/∂x² = −π²u and ∂²u/∂y² = +π²u. On the boundary u = 0 except on y = 1, where
u = sin(πx).

## Expected values

A-priori theory for P1 triangles on quasi-uniform meshes and a smooth solution (H² regularity
holds: the domain is convex and g is smooth):

- ‖u − u_h‖_L2 = O(h²) → `l2_order` = 2,
- |u − u_h|_H1 = O(h) → `h1_order` = 1.

(Brenner & Scott, *The Mathematical Theory of Finite Element Methods*, 3rd ed., Thm. 5.7.6 and
Aubin–Nitsche duality, §5.8.)

## Tolerance

abs 0.2 on both orders (physics-validation.md, "FEM convergence order (P1)"): the observed order
from two levels carries a pre-asymptotic part and depends on mesh irregularity of an unstructured
CDT mesh. The error norms must be computed with a quadrature of at least degree 2 above the
interpolant (the oracle uses a 6-point degree-4 rule); a nodal-only error would superconverge and
mislead.

## Oracle

`oracle.py` checks that u is harmonic (finite differences) and runs its own P1 solver on structured
meshes (h = 1/8 … 1/64). Result: L2 orders 1.982, 1.995, 1.999; H1 orders 0.991, 0.998, 0.999.
The oracle compares its finest pair with the case at abs 0.02.
