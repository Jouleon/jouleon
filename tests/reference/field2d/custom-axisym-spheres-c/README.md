# Concentric spheres, axisymmetric free geometry model (F4 axisymmetric, custom)

Status **`active`**. Tool `field2d_capacitance`, template `custom`, `model_kind`
axisymmetric, with `points`. Axisymmetric electrostatics (issue #308, package A2): whole-body
capacitance in F, stored energy in J and the field at points given as (r, z).

## Input

The r–z half plane (r ≥ 0). Three nested half discs, each a polygon of 128 segments whose
vertices lie on the circle, r = 0 exactly at the poles: `ball` a = 10 mm (copper, electrode
at 100 V), `dielectric` oil ε_r = 2.2 to b = 20 mm, `shell` to 22 mm (copper, ground
electrode). The axis needs no boundary condition. `mesh.max_element_size` 0.8 mm (the default
size follows the thin shell and would give more than 100 000 triangles). Points (r, z):
(0, 15) mm and (0, −12) mm on the axis, (10.607, 10.607) mm at 45° and (15, 0) mm at the
equator.

## Derivation

Gauss's law on a sphere of radius ρ around the ball, charge Q = C·V:
E(ρ) = Q/(4π·ε·ρ²), radial; V = ∫_a^b E dρ = Q/(4π·ε)·(1/a − 1/b), so

C = 4π·ε0·ε_r·a·b/(b − a) = 4.8957 pF (ε0 = 8.8541878128e-12 F/m, CODATA 2018),

stored energy per V² W = C/2 = 2.4478 pJ (the tool's `energy_j` is for the electrode at
1 V). Between the spheres φ(ρ) = V·a·(b − ρ)/((b − a)·ρ) and E = V·a·b/((b − a)·ρ²) along
the radius, so E_r = E·r/ρ and E_z = E·z/ρ; on the axis E_r = 0 by symmetry.

| point | ρ (mm) | φ (V) | E (V/m) |
|-------|--------|-------|---------|
| 0, 1, 2 | 15 | 33.333 | 8888.9 |
| 3 | 12 | 66.667 | 13888.9 |

## Tolerance

- C and W: rel 0.3 %. P1 over-estimates C (the energy of the discrete field is an upper
  bound at fixed potentials) and the error falls with h²; at this element size the measured
  error of the same spheres in `crates/jouleon-fem2d/tests/axisymmetric_electrostatics.rs`
  is about 1e-3. The inscribed polygons shrink the area-equivalent radii by (π/128)²/12 ≈ 5e-5,
  which lowers C by about the same fraction.
- E: abs 2 % of E at the point for every component, the accuracy class of the probe
  (`jouleon_fem2d::probe`, as in `probe-coax-e`). E_r on the axis: abs 1e-9 V/m; the
  axisymmetric probe fits a patch that reaches the axis together with its mirror image
  at r = 0 and sets E_r to 0 for a point on the axis.
- φ: abs 0.5 % of the applied voltage, 0.5 V (as in `probe-coax-e`).

Achieved (release, 4719 triangles): C and W +0.10 %; E components within +0.52 % of the local
field (largest on the north axis point), E_r = 0 on both axis points; φ within +0.22 % of V.

## Oracle

`oracle.py` takes the radii as the circumradii of the polygons, evaluates the closed form,
asserts by quadrature that ∫_a^b E dρ = V (1e-12) and that W = ∫ε·E²/2·4π·ρ² dρ equals C·V²/2
(1e-11), and takes φ from the quadrature of E from the point to the shell.
