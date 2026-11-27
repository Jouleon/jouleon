# Toroid inductance (F2 planar, top view)

Status **`pending`** (task P5-VER-01): `jouleon-fem2d` does not exist yet. Tool and field names are proposals, see [../README.md](../README.md#tool-and-field-names-are-proposals); renaming is allowed, changing inputs or values is not. Implementing task: P5-FEM-03.

## Model choice (deviation from the catalogue's "axisymmetric")

The catalogue lists this case as F2 axisymmetric. A toroid's winding current flows in the r-z
plane (poloidal) and its field is B_φ; the axisymmetric A_φ formulation describes φ-directed
currents and r-z fields, so it cannot represent a toroid winding. The case is therefore written in
the **planar top view**: the x-y plane is the plane of the ring, length_z = core height h; the
winding is two thin layers of z-directed current, +N·I inside the core (r_i…r1) and −N·I outside
(r2…r_o), each with uniform current density. This is exactly the idealised toroid of the formula.
The axisymmetric F2 check is `coaxial-coils-m`.

## Proposed tool interface

`field2d_extract_rl`, `template: "toroid_top_view"`, `geometry`: `r_core_inner` r1,
`r_core_outer` r2, `height` h (= length_z), `winding_thickness` t_w, `turns` N;
`materials.mu_r_core` (linear); `frequencies: [0.0]`. Result `results[0].l_h` (H, total).

## Input

r1 = 10 mm, r2 = 16 mm, h = 8 mm, N = 20, μ_r = 2000 (generic linear ferrite), t_w = 0.5 mm.

## Derivation

H(r) = N·I_enc(r)/(2πr): rising from 0 to N·I across the inner layer, N·I/(2πr) in the core,
falling to 0 across the outer layer, zero elsewhere. L = 2W/I², W = h·∫ μ·H²/2 · 2πr dr:

- core: μ0·μ_r·N²·h/(2π)·ln(r2/r1) = 6.0160465e-4 H (catalogue formula),
- inner layer: N²·h·μ0/(2π)·[r_i⁴·ln(r1/r_i)/(r1² − r_i²)² − (3r_i² − r1²)/(4(r1² − r_i²))] = 1.0664e-8 H,
- outer layer: N²·h·μ0/(2π)·[r_o⁴·ln(r_o/r2)/(r_o² − r2²)² − (3r_o² − r2²)/(4(r_o² − r2²))] = 6.666e-9 H,

L = 6.0162198e-4 H (the layers add 2.9e-5 relative). End turns on the top and bottom faces are not
part of the planar model, as in the textbook formula.

## Tolerance

rel 0.5 % (static FEM). With μ_r = 2000 almost all energy is in the core, a smooth 1/r field; the
case mainly checks material assignment per region, the N²·length_z scaling and the flux linkage of
stranded (distributed) windings.

## Oracle

`oracle.py` integrates μ·H(r)²·2πr over the three regions by quadrature and asserts that L lies
within 1e-3 above the core-only formula.
