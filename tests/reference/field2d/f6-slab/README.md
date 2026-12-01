# Slab with uniform source between two fixed temperatures (F6, Gmsh import)

Status **`active`** (V12-VER-01, issue #186). Tool `field2d_thermal`, template `msh`: the mesh
is a hand-written Gmsh MSH 2.2 text in `input.msh` (V12-FEM-03 import), so this case also checks
the `.msh` path of the tool. Acceptance 3 of issue #182.

## Input

Slab 0 ≤ x ≤ L = 10 mm, 0 ≤ y ≤ H = 2 mm, structured mesh 10 × 2 squares, each split along
the same diagonal (40 counter-clockwise triangles, physical surface 1 "slab"); λ = 50 W/(m·K),
q = 10⁸ W/m³; T = 20 °C on x = 0 and 50 °C on x = L (segments), top and bottom adiabatic.
Evaluation points: the interior node column x_i = i·L/10 at y = H/2 (these are mesh nodes).

## Derivation

The solution depends on x only: −λT'' = q, T(0) = T_L, T(L) = T_R:

T(x) = T_L + (T_R − T_L)·x/L + q·x·(L − x)/(2λ) = 20 + 3000·x + 10⁶·x·(L − x) (°C, x in m).

Heat leaving through a face = −λ·∂T/∂n·H: left λ·T'(0)·H = 50·13000·0.002 = 1300 W/m, right
−λ·T'(L)·H = 700 W/m; their sum is q·L·H = 2000 W/m. Largest nodal temperature 62 °C at
x = 6 and 7 mm (the continuous maximum 62.25 °C at 6.5 mm is not a node).

**P1 nodal exactness.** On this mesh the P1 stiffness matrix is the 5-point finite-difference
Laplacian and the load q·A/3 per triangle gives q·Δx·Δy per interior node (half on the adiabatic
rows). The 5-point scheme is exact for quadratic profiles, so the nodal values, the reactions at
the fixed faces and the interpolated values at the nodes are exact up to rounding. (On an
unstructured Delaunay mesh this does not hold in 2D; that is why the case brings its own mesh.)

## Tolerance

Nodal temperatures abs 1e-9 K, heat flows rel 1e-9, source rel 1e-12: rounding and the CG stop
criterion only.

Achieved (release, V12-VER-01): temperatures ≤ 2.5e-12 K, heat flows ≤ 5e-15 relative.

## Oracle

`oracle.py` generates the mesh text (`--print-msh`), asserts that `input.msh` equals it, and
evaluates T(x) and the face heat flows.
