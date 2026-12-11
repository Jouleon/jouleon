# Cylindrical capacitor, axisymmetric free geometry model (F4 axisymmetric, custom)

Status **`active`**. Tool `field2d_capacitance`, template `custom`, `model_kind`
axisymmetric, with `points`. Axisymmetric electrostatics (issue #308, package A2).

## Input

The r–z half plane, 0 ≤ z ≤ L = 10 mm. Three nested rectangles from the axis: `rod`
r ≤ a = 1 mm (copper, electrode at 1 V), `dielectric` FR4 ε_r = 4 to b = 3 mm, `tube` to
4 mm (copper, ground electrode). The end faces z = 0 and z = L carry no condition, so they
are natural boundaries (no flux leaves): the field is radial everywhere, without fringing.
Default mesh. Points (r, z): (2, 5) mm and (1.5, 1) mm, the second near an end face.

## Derivation

Gauss's law on a cylinder of radius r and length L around the rod, charge Q = C·V:
E(r) = Q/(2π·ε·L·r); V = ∫_a^b E dr = Q·ln(b/a)/(2π·ε·L), so

C = 2π·ε0·ε_r·L/ln(b/a) = 2.0256 pF,

W = C/2 = 1.0128 pJ per V². Between rod and tube φ(r) = V·ln(b/r)/ln(b/a) and
E_r = V/(r·ln(b/a)), E_z = 0: 0.63093 V and 606.83 V/m at r = 1.5 mm, 0.36907 V and
455.12 V/m at r = 2 mm.

## Tolerance

- C and W: rel 0.1 %. The field varies as 1/r, so P1 is not exact; the error falls with h²
  (`crates/jouleon-fem2d/tests/axisymmetric_electrostatics.rs`).
- E: abs 2 % of E at the point for every component, φ: abs 0.5 % of V (probe class, as in
  `probe-coax-e`).

Achieved (release, 66 896 triangles): C and W +0.012 %; E within 0.02 % of the local field,
E_z below 0.07 %; φ within 0.003 % of V.

## Oracle

`oracle.py` evaluates the closed form, asserts by quadrature that ∫_a^b E dr = V (1e-12) and
that W = ∫ε·E²/2·2π·r·L dr equals C·V²/2 (1e-11), and takes φ from the quadrature of E from
the point to the tube.
